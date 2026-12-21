// CPU-only Inkling-2-Mini prefill tracing. See logs/codex_live_router.txt for build command.
#include "llama.h"
#include "ggml-backend.h"
#include <nlohmann/json.hpp>
#include <algorithm>
#include <array>
#include <charconv>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iostream>
#include <limits>
#include <memory>
#include <numeric>
#include <stdexcept>
#include <string_view>
#include <vector>
#include <unistd.h>

using json = nlohmann::json;
using Clock = std::chrono::steady_clock;
constexpr int N = 128, K = 8, L = 48, LIMIT = 2048;
using Histogram = std::array<double, N>;

static void check(bool valid, const std::string &message) {
    if (!valid) throw std::runtime_error(message);
}

static const char *stage(int il) {
    if (il < 6) return "pre";
    if (il < 18) return "pass0";
    if (il < 24) return "post";
    return il < 36 ? "pass1" : "pass2";
}

static int physical(int il) {
    return il < 24 ? il : 6 + (il - 24) % 12;
}

static double bits(double p) {
    return p > 0 ? -p * std::log2(p) : 0;
}

// The top-k tensor is a view into argsort, with a full 128-entry row stride.
template<class T>
static T at(const ggml_tensor *t, int row, int col) {
    const auto *base = static_cast<const unsigned char *>(t->data);
    T value;
    std::memcpy(&value, base + row * t->nb[1] + col * t->nb[0], sizeof(value));
    return value;
}

enum Hook { PROBS, TOPK, WEIGHTS, SKIP };
static Hook identify(std::string_view name, int &il) {
    constexpr std::string_view prefixes[] = {
        "ffn_moe_probs-", "ffn_moe_topk-", "ffn_moe_weights_norm-"
    };
    for (int h = 0; h < SKIP; ++h) {
        auto prefix = prefixes[h];
        if (name.substr(0, prefix.size()) != prefix) continue;
        const auto end = name.data() + name.size();
        auto r = std::from_chars(name.data() + prefix.size(), end, il);
        if (r.ec == std::errc{} && r.ptr == end && il >= 0 && il < L) return Hook(h);
    }
    return SKIP;
}

struct Layer {
    int rows[SKIP]{};
    Histogram hits{}, dense{}, mass{};
    double entropy = 0, selected_entropy = 0;
    std::vector<std::array<int32_t, K>> ids;

    void observe(const ggml_tensor *t, Hook hook) {
        const int width = hook == PROBS ? N : K;
        check(t->type == (hook == TOPK ? GGML_TYPE_I32 : GGML_TYPE_F32) &&
              t->ne[0] == width && t->ne[2] == 1 && t->ne[3] == 1 &&
              t->data && t->buffer && ggml_backend_buffer_is_host(t->buffer),
              std::string("Unexpected shape/type/device for ") + t->name);
        for (int r = 0; r < t->ne[1]; ++r) {
            if (hook == PROBS) {
                double sum = 0;
                for (int j = 0; j < N; ++j) {
                    const float x = at<float>(t, r, j);
                    if (!(x >= 0 && x <= 1)) throw std::runtime_error("Invalid sigmoid");
                    sum += x;
                }
                check(sum > 0, "Zero router sum");
                for (int j = 0; j < N; ++j) {
                    const double p = at<float>(t, r, j) / sum;
                    dense[j] += p;
                    entropy += bits(p);
                }
            } else if (hook == TOPK) {
                std::array<bool, N> seen{};
                auto &selected = ids.emplace_back();
                for (int j = 0; j < K; ++j) {
                    const int id = at<int32_t>(t, r, j);
                    check(id >= 0 && id < N && !seen[id], "Invalid or duplicate top-k ID");
                    seen[id] = true;
                    selected[j] = id;
                    ++hits[id];
                }
            } else {
                const auto &selected = ids.at(rows[WEIGHTS]);
                double sum = 0;
                for (int j = 0; j < K; ++j) {
                    const double p = at<float>(t, r, j);
                    check(p >= 0 && p <= 1.00001, "Invalid selected weight");
                    selected_entropy += bits(p);
                    mass[selected[j]] += p;
                    sum += p;
                }
                check(std::abs(sum - 1) < 1e-5, "Selected weights do not sum to one");
            }
            ++rows[hook];
        }
    }

    json finish(int il, int n) const {
        for (int h = 0; h < SKIP; ++h) {
            check(rows[h] == n, "Layer " + std::to_string(il) + " hook " + std::to_string(h) +
                  " captured " + std::to_string(rows[h]) + " rows, expected " + std::to_string(n));
        }
        std::vector<int> top(N);
        std::iota(top.begin(), top.end(), 0);
        std::stable_sort(top.begin(), top.end(), [&](int i, int j) { return hits[i] > hits[j]; });
        top.resize(K);
        auto average = [n](Histogram values, int factor = 1) {
            for (auto &v : values) v /= n * factor;
            return values;
        };
        return {{"il", il}, {"stage", stage(il)}, {"physical_layer", physical(il)},
                {"n_tokens", n}, {"expert_freq", average(hits, K)}, {"top8_experts", top},
                {"mean_entropy_bits", entropy/n}, {"mean_router_prob", average(dense)},
                {"mean_selected_entropy_bits", selected_entropy/n}, {"mean_selected_mass", average(mass)}};
    }
};

struct Trace {
    std::array<Layer, L> layers;
    std::exception_ptr failure;

    static bool callback(ggml_tensor *t, bool ask, void *user) noexcept {
        auto &trace = *static_cast<Trace *>(user);
        int il = -1;
        Hook hook = identify(t->name, il);
        if (ask) return hook != SKIP && !trace.failure;
        try {
            if (hook != SKIP) trace.layers[il].observe(t, hook);
            return true;
        } catch (...) {
            trace.failure = std::current_exception();
            return false;
        }
    }
};

static json run(const char *path, const json &prompts) {
    auto mp = llama_model_default_params();
    ggml_backend_dev_t devices[] = {nullptr};
    mp.devices = devices;
    mp.n_gpu_layers = 0;
    mp.split_mode = LLAMA_SPLIT_MODE_NONE;
    mp.load_mode = LLAMA_LOAD_MODE_MMAP;
    const auto start = Clock::now();
    std::unique_ptr<llama_model, decltype(&llama_model_free)> model(
        llama_model_load_from_file(path, mp), llama_model_free);
    check(model != nullptr, "Cannot load model");
    char arch[128]{};
    llama_model_meta_val_str(model.get(), "general.architecture", arch, sizeof arch);
    check(std::string_view(arch) == "inkling2_loop" && llama_model_n_layer(model.get()) == L,
          "Expected a 48-layer inkling2_loop model");

    Trace trace;
    auto cp = llama_context_default_params();
    cp.n_ctx = cp.n_batch = LIMIT;
    cp.n_ubatch = 256;
    cp.n_threads = cp.n_threads_batch = 16;
    cp.offload_kqv = cp.op_offload = false;
    cp.cb_eval = Trace::callback;
    cp.cb_eval_user_data = &trace;
    std::unique_ptr<llama_context, decltype(&llama_free)> ctx(
        llama_init_from_model(model.get(), cp), llama_free);
    check(ctx != nullptr, "Cannot initialize CPU context");
    std::unique_ptr<llama_batch_ext, decltype(&llama_batch_ext_free)> batch(
        llama_batch_ext_init(ctx.get()), llama_batch_ext_free);
    check(batch != nullptr, "Cannot create batch");
    const double load_s = std::chrono::duration<double>(Clock::now()-start).count();
    json out = {{"model", path}, {"device", "CPU"}, {"load_s", load_s},
                {"n_threads",16}, {"n_ctx",LIMIT}, {"n_batch",LIMIT}, {"n_ubatch",256},
                {"expert_freq_definition", "biased top-8 selection count / (8 * n_tokens)"},
                {"mean_entropy_bits_definition", "mean per-token Shannon entropy of 128 unbiased sigmoid scores normalized by their sum"},
                {"mean_selected_entropy_bits_definition", "mean Shannon entropy of the model's 8 normalized selected weights before scaling"},
                {"prompts", json::array()}};
    for (const auto &p : prompts) {
        auto text = p.at("text").get<std::string>();
        auto id = p.at("id");
        check(text.size() <= std::numeric_limits<int32_t>::max(), "Text too large");
        std::array<llama_token, LIMIT> tokens;
        int n = llama_tokenize(llama_model_get_vocab(model.get()), text.data(), text.size(),
                               tokens.data(), LIMIT, false, false);
        check(n > 0, "Expected 1..2048 raw tokens for prompt " + id.dump());
        llama_memory_clear(llama_get_memory(ctx.get()), true);
        llama_batch_ext_clear(batch.get());
        trace = Trace{};
        for (llama_pos pos = 0; pos < n; ++pos) {
            int idx = llama_batch_ext_add_token(batch.get(), 0, tokens[pos]);
            check(idx == pos && llama_batch_ext_set_pos(batch.get(), idx, &pos), "Batch input error");
        }
        check(llama_batch_ext_set_output_logits(batch.get(), n-1, true), "Batch output error");
        const auto t0 = Clock::now();
        int status = llama_process(ctx.get(), LLAMA_PROCESS_TYPE_DECODE, batch.get());
        llama_synchronize(ctx.get());
        const double seconds = std::chrono::duration<double>(Clock::now()-t0).count();
        if (trace.failure) std::rethrow_exception(trace.failure);
        check(status == 0, "Prefill failed with status " + std::to_string(status));
        json layers = json::array();
        for (int il = 0; il < L; ++il) layers.push_back(trace.layers[il].finish(il, n));
        out["prompts"].push_back({{"id",id}, {"n_tokens",n}, {"prefill_s",seconds}, {"layers",std::move(layers)}});
        std::cerr << id << ": " << n << " tokens, " << seconds << " s, 48 layers\n";
    }
    return out;
}

int main(int argc, char **argv) {
    if (argc != 4) {
        std::cerr << "usage: probe/live_router_trace <model.gguf> <prompts_in.json> <trace_out.json>\n";
        return 2;
    }
    try {
        check(setenv("CUDA_VISIBLE_DEVICES", "-1", 1) == 0, "Unable to mask CUDA");
        const int priority = nice(5);
        (void)priority;
        std::ifstream input(argv[2]);
        check(input.good(), "Cannot open input");
        const auto prompts = json::parse(input);
        check(prompts.is_array() && !prompts.empty(), "Expected a nonempty JSON array");
        llama_backend_init();
        auto result = run(argv[1], prompts);
        llama_backend_free();
        std::ofstream output;
        output.exceptions(std::ios::failbit | std::ios::badbit);
        output.open(argv[3]);
        output << result << '\n';
        output.close();
    } catch (const std::exception &e) {
        std::cerr << "live_router_trace: " << e.what() << '\n';
        return 1;
    }
}

