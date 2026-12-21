# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy>=2"]
# ///
"""Static comparison of programming languages with the original Inkling probe."""
import hashlib
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import router_probe as rp
from router_probe import ROOT, np

FORMATS = ("F14_TRS_REWRITE", "F23_ROUTER_OPT_TRS", "F3_HOARE_FORMAL", "F5_MINJSON_NATIVE")

RUST = r"""
use std::collections::{BTreeMap, HashMap, VecDeque};
use std::io::{self, BufRead, Write};
use std::hash::Hash;
use std::num::ParseIntError;

#[derive(Debug)]
enum Error {
    Invalid(String),
    Missing,
    Number(ParseIntError),
    Io(io::Error),
}

impl From<ParseIntError> for Error {
    fn from(err: ParseIntError) -> Self { Self::Number(err) }
}

impl From<io::Error> for Error {
    fn from(err: io::Error) -> Self { Self::Io(err) }
}

#[derive(Debug, PartialEq)]
enum Command<'a> {
    Put(&'a str, i64),
    Add(&'a str, i64),
    Remove(&'a str),
    Get(&'a str),
}

fn parse(line: &str) -> Result<Command<'_>, Error> {
    use Command::*;
    let args: Vec<_> = line.split_ascii_whitespace().collect();
    match args.as_slice() {
        ["put", k, v] => Ok(Put(k, v.parse()?)),
        ["add", k, v] => Ok(Add(k, v.parse()?)),
        ["del", k] => Ok(Remove(k)),
        ["get", k] => Ok(Get(k)),
        _ => Err(Error::Invalid(line.to_owned())),
    }
}

#[derive(Default)]
struct Store {
    values: BTreeMap<String, i64>,
}

impl Store {
    fn apply(&mut self, cmd: Command<'_>) -> Option<i64> {
        match cmd {
            Command::Put(k, v) => self.values.insert(k.into(), v),
            Command::Remove(k) => self.values.remove(k),
            Command::Get(k) => self.values.get(k).copied(),
            Command::Add(k, n) => {
                let v = self.values.entry(k.into()).or_default();
                *v = v.checked_add(n)?;
                Some(*v)
            }
        }
    }

    fn scan<'a>(&'a self, prefix: &'a str) -> impl Iterator<Item=(&'a str, i64)> + 'a {
        self.values.iter()
            .filter(move |(key, _)| key.starts_with(prefix))
            .map(|(key, &v)| (key.as_str(), v))
    }
}

fn run<R: BufRead, W: Write>(r: R, mut w: W) -> Result<(), Error> {
    let mut db = Store::default();
    for line in r.lines() {
        let line = line?;
        if line.trim().is_empty() { continue; }
        match db.apply(parse(&line)?) {
            Some(v) => writeln!(w, "{v}")?,
            None => writeln!(w, "-")?,
        }
    }
    Ok(())
}

fn group_by<T, K, F>(items: impl IntoIterator<Item=T>, key: F) -> HashMap<K, Vec<T>>
where
    K: Eq + Hash,
    F: Fn(&T) -> K,
{
    let mut buckets = HashMap::new();
    for item in items {
        buckets.entry(key(&item)).or_insert_with(Vec::new).push(item);
    }
    buckets
}

struct Window<T> {
    limit: usize,
    data: VecDeque<T>,
}

impl<T> Window<T> {
    fn new(limit: usize) -> Self {
        assert!(limit > 0);
        Self { limit, data: VecDeque::with_capacity(limit) }
    }

    fn push(&mut self, value: T) -> Option<T> {
        let old = if self.data.len() == self.limit {
            self.data.pop_front()
        } else { None };
        self.data.push_back(value);
        old
    }

    fn latest(&self) -> Option<&T> { self.data.back() }
}

macro_rules! check_cases {
    ($f:expr; $($input:expr => $want:expr),+ $(,)?) => {{
        $(assert_eq!(($f)($input), $want);)+
    }};
}

#[test]
fn window_evicts_oldest() {
    let mut buf = Window::new(2);
    check_cases!(|v| buf.push(v); 3 => None, 4 => None, 5 => Some(3));
    assert_eq!(buf.latest(), Some(&5));
}

trait Record: Sized {
    fn id(&self) -> u64;
    fn decode(fields: &[&str]) -> Result<Self, Error>;
}

fn load<T: Record>(text: &str) -> Result<BTreeMap<u64, T>, Error> {
    text.lines().filter(|s| !s.is_empty()).map(|s| {
        let fields = s.split('|').collect::<Vec<_>>();
        let row = T::decode(&fields)?;
        Ok((row.id(), row))
    }).collect()
}
"""

HASKELL = r"""
module Ledger where

import Control.Monad (foldM, guard)
import Data.Char (isSpace)
import Data.List (foldl')
import qualified Data.Map.Strict as M
import qualified Data.Set as S
import Text.Read (readMaybe)

type Key = String
type Store = M.Map Key Int

data Command = Put Key Int | Add Key Int | Remove Key | Get Key
    deriving (Show, Eq)

data Failure = Missing Key | Invalid String | Negative Int
    deriving (Show, Eq)

parseCommand :: String -> Either Failure Command
parseCommand line =
    case words line of
      ["put", k, v] -> Put k <$> number v
      ["add", k, v] -> Add k <$> number v
      ["del", k]    -> Right (Remove k)
      ["get", k]    -> Right (Get k)
      _             -> Left (Invalid line)
  where
    number s = maybe (Left (Invalid s)) Right (readMaybe s)

apply :: Store -> Command -> Either Failure (Store, Maybe Int)
apply db cmd = case cmd of
    Put k v -> write k v
    Add k n -> let v = M.findWithDefault 0 k db in write k (v+n)
    Remove k -> Right (M.delete k db, M.lookup k db)
    Get k -> do
        v <- maybe (Left (Missing k)) Right (M.lookup k db)
        pure (db, Just v)
  where
    write k v
        | v < 0     = Left (Negative v)
        | otherwise = Right (M.insert k v db, Just v)

execute :: String -> Either Failure [Maybe Int]
execute input = do
    commands <- traverse parseCommand (filter (not . all isSpace) (lines input))
    (_, output) <- foldM step (M.empty, []) commands
    pure (reverse output)
  where
    step (store, acc) cmd = do
        (store', val) <- apply store cmd
        pure (store', val : acc)

data Tree a = Empty | Node (Tree a) a (Tree a)
    deriving (Eq, Show)

instance Functor Tree where
    fmap _ Empty = Empty
    fmap f (Node l x r) = Node (fmap f l) (f x) (fmap f r)

instance Foldable Tree where
    foldMap _ Empty = mempty
    foldMap f (Node l x r) = foldMap f l <> f x <> foldMap f r

insert :: Ord a => a -> Tree a -> Tree a
insert x Empty = Node Empty x Empty
insert x t@(Node l y r)
    | x < y = Node (insert x l) y r
    | x > y = Node l y (insert x r)
    | otherwise = t

fromList :: Ord a => [a] -> Tree a
fromList = foldl' (flip insert) Empty

paths :: Ord a => M.Map a [a] -> a -> a -> [[a]]
paths graph start end = walk S.empty start
  where
    walk seen x
        | x == end = [[x]]
        | otherwise = do
            let seen' = S.insert x seen
            y <- M.findWithDefault [] x graph
            guard (S.notMember y seen')
            rest <- walk seen' y
            pure (x : rest)

runs :: Eq a => [a] -> [(a, Int)]
runs [] = []
runs (x:xs) = let (same, rest) = span (== x) xs
              in (x, 1 + length same) : runs rest

histogram :: Ord a => [a] -> M.Map a Int
histogram = foldl' (\m x -> M.insertWith (+) x 1 m) M.empty

splitFields :: String -> [String]
splitFields input =
    case break (== '|') input of
      (a, []) -> [a]
      (a, _:xs) -> a : splitFields xs

class Record a where
    recordId :: a -> Int
    decode :: [String] -> Maybe a

loadRows :: Record a => String -> Maybe (M.Map Int a)
loadRows input = do
    rows <- traverse (decode . splitFields) (lines input)
    pure $ M.fromList [(recordId x, x) | x <- rows]

data Expr = Lit Int | Var Key | Plus Expr Expr | Div Expr Expr
          | Let Key Expr Expr
    deriving (Eq, Show)

eval :: Store -> Expr -> Maybe Int
eval env term = case term of
    Lit n -> Just n
    Var k -> M.lookup k env
    Plus x y -> (+) <$> eval env x <*> eval env y
    Div x y -> do
        n <- eval env x
        d <- eval env y
        guard (d /= 0)
        return (n `div` d)
    Let k rhs body -> do
        v <- eval env rhs
        eval (M.insert k v env) body

freeVars :: Expr -> S.Set Key
freeVars (Lit _) = S.empty
freeVars (Var k) = S.singleton k
freeVars (Plus x y) = freeVars x `S.union` freeVars y
freeVars (Div x y) = freeVars x `S.union` freeVars y
freeVars (Let k x y) = freeVars x `S.union` S.delete k (freeVars y)

zipExact :: [a] -> [b] -> Maybe [(a,b)]
zipExact [] [] = Just []
zipExact (x:xs) (y:ys) = ((x,y) :) <$> zipExact xs ys
zipExact _ _ = Nothing
"""

SQL = r"""
CREATE TABLE departments (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    parent_id bigint REFERENCES departments(id) ON DELETE RESTRICT,
    name text NOT NULL UNIQUE,
    CHECK (id <> parent_id)
);

CREATE TABLE employees (
    id bigint PRIMARY KEY,
    department_id bigint NOT NULL REFERENCES departments,
    manager_id bigint REFERENCES employees,
    email text NOT NULL UNIQUE,
    hired_on date NOT NULL DEFAULT CURRENT_DATE,
    salary numeric(12,2) NOT NULL CHECK (salary > 0)
);

CREATE TABLE shifts (
    employee_id bigint NOT NULL REFERENCES employees,
    started_at timestamptz NOT NULL,
    ended_at timestamptz,
    PRIMARY KEY (employee_id, started_at),
    CHECK (ended_at IS NULL OR ended_at > started_at)
);

CREATE UNIQUE INDEX one_active_shift ON shifts(employee_id) WHERE ended_at IS NULL;

WITH RECURSIVE org AS (
    SELECT id, name, parent_id, ARRAY[id] AS path, 0 AS depth
    FROM departments WHERE parent_id IS NULL
    UNION ALL
    SELECT d.id, d.name, d.parent_id, o.path || d.id, o.depth + 1
    FROM departments d JOIN org o ON d.parent_id = o.id
    WHERE NOT d.id = ANY(o.path)
)
SELECT o.name, o.depth, count(e.id) AS headcount, coalesce(sum(e.salary), 0) AS payroll
FROM org o LEFT JOIN employees e ON e.department_id = o.id
GROUP BY o.id, o.name, o.depth, o.path
ORDER BY o.path;

WITH ranked AS (
    SELECT e.*, dense_rank() OVER w AS salary_rank,
           lag(salary) OVER w - salary AS gap
    FROM employees e
    WINDOW w AS (PARTITION BY department_id ORDER BY salary DESC)
)
SELECT d.name, r.email, r.salary, r.gap
FROM ranked r JOIN departments d ON d.id = r.department_id
WHERE r.salary_rank <= 3
ORDER BY d.name, r.salary DESC, r.id;

WITH daily AS (
    SELECT employee_id, started_at::date AS day,
           sum(extract(epoch FROM ended_at - started_at)) / 3600 AS hours
    FROM shifts
    WHERE ended_at IS NOT NULL
    GROUP BY employee_id, started_at::date
), totals AS (
    SELECT employee_id, day, hours,
           sum(hours) OVER (
               PARTITION BY employee_id ORDER BY day
               RANGE BETWEEN INTERVAL '6 days' PRECEDING AND CURRENT ROW
           ) AS weekly_hours
    FROM daily
)
SELECT e.email, t.day, t.weekly_hours
FROM totals t JOIN employees e ON t.employee_id = e.id
WHERE t.weekly_hours > 40
ORDER BY t.weekly_hours DESC;

SELECT d.name, count(*) FILTER (WHERE e.hired_on >= current_date - 90) AS recent,
       round(avg(e.salary), 2) AS mean_salary,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY e.salary) AS median_salary
FROM departments d JOIN employees e ON e.department_id = d.id
GROUP BY d.id, d.name
HAVING count(*) >= 5
ORDER BY mean_salary DESC;

SELECT e.id, e.email, last_shift.started_at
FROM employees e
LEFT JOIN LATERAL (
    SELECT started_at FROM shifts
    WHERE employee_id = e.id
    ORDER BY started_at DESC LIMIT 1
) AS last_shift ON true
WHERE NOT EXISTS (
    SELECT 1 FROM shifts s WHERE s.employee_id = e.id AND s.ended_at IS NULL
);

BEGIN;
WITH changed AS (
    UPDATE employees e SET salary = round(e.salary * 1.03, 2)
    FROM departments d
    WHERE e.department_id = d.id AND d.name = 'Support'
    RETURNING e.id, e.department_id, e.salary
)
SELECT department_id, count(*), sum(salary)
FROM changed GROUP BY department_id;
COMMIT;

WITH work_days AS (
    SELECT DISTINCT employee_id, started_at::date AS day
    FROM shifts
), islands AS (
    SELECT employee_id, day,
           day - row_number() OVER (PARTITION BY employee_id ORDER BY day)::int AS grp
    FROM work_days
), streaks AS (
    SELECT employee_id, min(day) AS first_day, max(day) AS last_day, count(*) AS days
    FROM islands GROUP BY employee_id, grp
)
SELECT DISTINCT ON (employee_id) employee_id, first_day, last_day, days
FROM streaks
ORDER BY employee_id, days DESC, last_day DESC;

CREATE VIEW salary_bands AS
SELECT department_id, id, salary,
       ntile(4) OVER (PARTITION BY department_id ORDER BY salary, id) AS quartile
FROM employees;

SELECT d.name, b.quartile, count(*) AS staff, min(b.salary), max(b.salary)
FROM salary_bands b
JOIN departments d ON d.id = b.department_id
GROUP BY GROUPING SETS ((d.name, b.quartile), (d.name), ())
ORDER BY d.name NULLS LAST, b.quartile NULLS LAST;
"""

LISP = r"""
(ns ledger.core
  (:require [clojure.string :as str]
            [clojure.set :as set]))

(defn parse-command [line]
  (let [[op k v & more] (str/split (str/trim line) #"\s+")]
    (when (and k (empty? more))
      (case op
        ("put" "add") (when-let [n (some-> v parse-long)]
                        [(keyword op) k n])
        ("get" "del") (when-not v [(keyword op) k])
        nil))))

(defn step [{:keys [db history] :as state} [op k n]]
  (let [prev (get db k)
        next-db (case op
                  :put (assoc db k n)
                  :add (update db k (fnil + 0) n)
                  :del (dissoc db k)
                  :get db)
        result (if (= op :del) prev (get next-db k))]
    (-> state
        (assoc :db next-db)
        (update :history conj [op k result]))))

(defn execute [input]
  (->> (str/split-lines input)
       (remove str/blank?)
       (keep parse-command)
       (reduce step {:db {} :history []})))

(defmacro with-snapshot [store & body]
  `(let [db# ~store
         before# @db#]
     (try
       ~@body
       (catch Exception e#
         (reset! db# before#)
         (throw e#)))))

(defn merge-spans [spans]
  (reduce
    (fn [acc [a b :as span]]
      (let [[lo hi] (peek acc)]
        (cond
          (>= a b) acc
          (or (nil? hi) (> a hi)) (conj acc span)
          :else (conj (pop acc) [lo (max b hi)]))))
    [] (sort-by first spans)))

(defn shortest-path [graph start target]
  (loop [queue (conj clojure.lang.PersistentQueue/EMPTY [start])
         seen #{start}]
    (when-let [path (peek queue)]
      (let [node (peek path)
            fresh (set/difference (set (get graph node)) seen)]
        (if (= node target)
          path
          (recur (into (pop queue) (map #(conj path %) fresh))
                 (into seen fresh)))))))

(defn join-by [left right key-fn]
  (let [index (group-by key-fn right)]
    (for [x left
          y (get index (key-fn x))]
      (merge x y))))

(defn rolling-mean [width xs]
  (->> xs
       (partition width 1)
       (map #(/ (reduce + %) width))))

(defn balances [transactions]
  (reduce (fn [m {:keys [from to amount]}]
            (-> m
                (update from (fnil - 0) amount)
                (update to (fnil + 0) amount)))
          {} transactions))

(defprotocol RowData
  (row-id [this])
  (row-fields [this]))

(defn index-rows [rows]
  (into {} (map (juxt row-id identity)) rows))

(defn export-rows [rows]
  (->> rows
       (sort-by row-id)
       (map #(str/join "|" (row-fields %)))
       (str/join "\n")))

(defn nested-keys [m]
  (letfn [(walk [path value]
            (if (map? value)
              (mapcat (fn [[k v]] (walk (conj path k) v)) value)
              [[path value]]))]
    (into {} (walk [] m))))

(defn top-by [k n xs]
  (->> xs
       (group-by k)
       (reduce-kv (fn [out label items]
                    (assoc out label (take n (sort-by :score > items))))
                  {})))

(defn distinct-by [f]
  (fn [rf]
    (let [seen (volatile! #{})]
      (fn
        ([] (rf))
        ([acc] (rf acc))
        ([acc x]
         (let [k (f x)]
           (if (contains? @seen k)
             acc
             (do (vswap! seen conj k)
                 (rf acc x)))))))))

(defn parse-fields [s]
  (str/split s #"\|" -1))
"""

# Shared schemas keep the domain vocabulary comparable. Each language uses
# its own record mapping, query and validation idioms.
SCHEMAS = [
    ("Product", "sku", "price", "stock"),
    ("Invoice", "customer", "amount", "discount"),
    ("Shipment", "carrier", "weight", "distance"),
    ("Account", "owner", "balance", "credit"),
    ("Project", "title", "budget", "spent"),
    ("Sensor", "station", "reading", "threshold"),
    ("Ticket", "queue", "priority", "attempts"),
    ("Batch", "warehouse", "quantity", "reserved"),
    ("Device", "model", "capacity", "usage"),
    ("Campaign", "channel", "views", "clicks"),
    ("Session", "region", "duration", "events"),
    ("Payment", "currency", "gross", "fee"),
]


def records(name, key, a, b):
    table = name.lower() + "s"
    prefix = name.lower()
    label, left, right = [prefix + x.capitalize() for x in (key, a, b)]
    return dict(
        Rust=f"""
#[derive(Debug, Clone, PartialEq)]
struct {name} {{
    id: u64,
    {key}: String,
    {a}: i64,
    {b}: i64,
}}

impl Record for {name} {{
    fn id(&self) -> u64 {{ self.id }}

    fn decode(fields: &[&str]) -> Result<Self, Error> {{
        match fields {{
            [id, {key}, {a}, {b}] if !{key}.is_empty() => Ok(Self {{
                id: id.parse()?,
                {key}: (*{key}).to_owned(),
                {a}: {a}.parse()?,
                {b}: {b}.parse()?,
            }}),
            _ => Err(Error::Missing),
        }}
    }}
}}
""",
        Haskell=f"""
data {name} = {name}
    {{ {prefix}Id :: !Int
    , {label} :: String
    , {left} :: !Int
    , {right} :: !Int
    }} deriving (Eq, Show)

instance Record {name} where
    recordId = {prefix}Id
    decode [i, k, x, y]
        | not (null k) = {name} <$> readMaybe i <*> pure k <*> readMaybe x <*> readMaybe y
    decode _ = Nothing

{prefix}Totals :: [{name}] -> M.Map String Int
{prefix}Totals rows = M.fromListWith (+)
    [({label} x, {left} x) | x <- rows, {right} x > 0]
""",
        SQL=f"""
CREATE TABLE {table} (
    id bigint PRIMARY KEY,
    {key} text NOT NULL CHECK (length({key}) > 0),
    {a} bigint NOT NULL,
    {b} bigint NOT NULL DEFAULT 0 CHECK ({b} >= 0),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX {table}_recent ON {table} ({key}, updated_at DESC);

WITH latest AS (
    SELECT *, row_number() OVER (
        PARTITION BY {key} ORDER BY updated_at DESC, id
    ) AS seq FROM {table}
)
SELECT {key}, sum({a}) AS total, max({b}) AS peak
FROM latest WHERE seq <= 10
GROUP BY {key} HAVING sum({a}) > 0
ORDER BY total DESC, {key};
""",
        Lisp=f"""
(defrecord {name} [id {key} {a} {b}]
  RowData
  (row-id [_] id)
  (row-fields [_] [id {key} {a} {b}]))

(defn parse-{prefix} [s]
  (let [[i k x y :as fields] (parse-fields s)]
    (when (and (= 4 (count fields)) (not (str/blank? k)))
      (let [nums (mapv parse-long [i x y])]
        (when (every? some? nums)
          (let [[id {a} {b}] nums]
            (->{name} id k {a} {b})))))))

(defn {prefix}-totals [rows]
  (reduce (fn [m {{:keys [{key} {a} {b}]}}]
            (if (pos? {b})
              (update m {key} (fnil + 0) {a})
              m))
          {{}} rows))
""")

ORDER = ["Python", "Rust", "Haskell", "SQL", "Lisp", "Prose"]
BASE = dict(Rust=RUST, Haskell=HASKELL, SQL=SQL, Lisp=LISP)
METRICS = ("layer0_cosine", "layer0_jaccard", "loop_layerwise_cosine", "loop_layerwise_jaccard")


def similarity(a, b):
    comp = rp.metrics(a, b)
    return {f"{k}_{m}": comp[k][m] for k in ("layer0", "loop_layerwise")
            for m in ("cosine", "jaccard")}


def matrices(refs):
    return {key: [[similarity(refs[a], refs[b])[key] for b in ORDER] for a in ORDER]
            for key in METRICS}


def mine(ids, pieces, routes, refs):
    # Each token is an 8-hot vector in each block. Compare within block,
    # then average the twelve cosines before computing worst-case margins.
    targets = np.stack([rp.unit(refs[lang][1:]) for lang in ORDER], axis=-1)
    idx = routes[ids, 1:]
    cosine = targets[np.arange(12)[None, :, None], idx].sum(axis=2).mean(axis=1) / np.sqrt(8)
    delta = cosine[:, :-1] - cosine[:, -1:]
    valid = np.array([rp.tokenize(pieces[i]) == (i,) for i in ids])
    lo, hi = delta.min(axis=1), delta.max(axis=1)

    def collect(score, count):
        choices = []
        for j in np.argsort(-score, kind="stable"):
            if not valid[j] or score[j] <= 0:
                continue
            tid = ids[j]
            choices.append(dict(id=tid, marker=pieces[tid], min_delta=float(lo[j]),
                                max_delta=float(hi[j]), cosine=dict(zip(ORDER, cosine[j].tolist())),
                                delta=dict(zip(ORDER[:-1], delta[j].tolist()))))
            if len(choices) == count:
                break
        return choices

    return dict(candidates=len(ids), standalone=int(valid.sum()),
                positive_all=int(((lo > 0) & valid).sum()), negative_all=int(((hi < 0) & valid).sum()),
                code_top25=collect(lo, 25), prose_bottom15=collect(-hi, 15))


def write_report(data):
    m = data["matrices"]
    lines = ["Inkling static routing, CPU only. No attention, expert FFNs or live activation traces.",
             "Tokens " + ", ".join(f"{lang} {data['corpora'][lang]['tokens']}" for lang in ORDER),
             "Within-layer cosines averaged over blocks 6-17. Rows and columns use the same order.",
             "             Python    Rust Haskell     SQL    Lisp   Prose"]
    for name, row in zip(ORDER, m["loop_layerwise_cosine"]):
        lines.append(f"{name:10}" + "".join(f"{v:8.4f}" for v in row))
    for key in ("layer0_cosine", "layer0_jaccard", "loop_layerwise_jaccard"):
        lines.append(f"Python {key} vs Rust/Haskell/SQL/Lisp/Prose "
                     + " ".join(f"{x:.4f}" for x in m[key][0][1:]))
    lines.append("Scaffold loop cosine vs Rust/Haskell/SQL/Lisp, then Python/Prose")
    for name, row in data["scaffolds"].items():
        values = row["vs"]
        lines.append(f"{name:20} " + " ".join(f"{values[k]['loop_layerwise_cosine']:.4f}"
                                               for k in ORDER[1:5] + ['Python','Prose']))
    v = data["markers"]
    lines.append(f"{v['standalone']} standalone markers. {v['positive_all']} favor all five languages, "
                 f"{v['negative_all']} favor prose over all five.")
    for name, group, key in [("Code", "code_top25", "min_delta"), ("Prose", "prose_bottom15", "max_delta")]:
        lines.append(name + " worst-case margins " +
                     ", ".join(f"{x['marker']!r} {x[key]:+.4f}" for x in v[group][:5]))
    diff = np.array(m["loop_layerwise_cosine"]) - np.array(data["handwritten_only"]["loop_layerwise_cosine"])
    lines.append(f"Removing generated record sections changes pairwise loop cosines by at most {abs(diff).max():.4f}.")
    lines.append("F23 leads the four scaffolds in loop cosine for all four new corpora. SQL is nearly tied with F14.")
    lines.append("On handwritten sections alone, F14 leads SQL and F23 leads Rust, Haskell and Lisp.")
    lines.append("Corpus-specific similarities do not establish task performance or language-specific experts.")
    assert len(lines) <= 25
    (ROOT / "logs/codex_xlang_probe.txt").write_text("\n".join(lines)+"\n")


def main():
    meta, tensors = rp.directory()
    decode = rp.byte_decoder()
    pieces = [decode(x) if typ == 1 else "" for x, typ in
              zip(meta["tokenizer.ggml.tokens"], meta["tokenizer.ggml.token_type"], strict=True)]
    tasks = json.loads((ROOT / "bench/tasks.json").read_text())
    # Restrict the original sampling function to the four named renderers plus prose.
    registry = rp.FORMAT_REGISTRY
    try:
        rp.FORMAT_REGISTRY = {k: registry[k] for k in (*FORMATS, "F0_EN_PROSE")}
        original, prompts = rp.samples(tasks, pieces)
    finally:
        rp.FORMAT_REGISTRY = registry
    samples = dict(Python=original["REF_PYTHON"], Prose=original["REF_PROSE"])
    base = samples.copy()
    hashes = {}
    for lang, text in BASE.items():
        base[lang] = rp.tokenize(text.strip())
        source = (text + "".join(records(*s)[lang] for s in SCHEMAS[:8])).strip()
        hashes[lang] = hashlib.sha256(source.encode()).hexdigest()
        samples[lang] = rp.tokenize(source)
        assert 2500 <= len(samples[lang]) <= 4000, (lang, len(samples[lang]))
    scaffolds = {k: prompts[k]["SCAFFOLD"] for k in FORMATS}
    ids = [i for i, s in enumerate(pieces) if re.fullmatch("[ -~]{1,12}", s) and rp.marker(s)]
    used = set(ids)
    for seq in [*samples.values(), *base.values(), *scaffolds.values()]:
        used.update(seq)
    routes = rp.project(tensors, sorted(used))
    refs = {k: rp.distribution(list(samples[k]), routes) for k in ORDER}
    hand = {k: rp.distribution(list(base[k]), routes) for k in ORDER}
    corpora = {k: dict(tokens=len(samples[k]), unique=len(set(samples[k])),
                       handwritten_tokens=len(base[k]), sha256=hashes.get(k),
                       distributions={str(l): row.tolist() for l,row in zip(rp.LAYERS, refs[k])})
               for k in ORDER}
    results = {}
    for name, seq in scaffolds.items():
        d = rp.distribution(seq, routes)
        results[name] = dict(tokens=len(seq), ids=seq,
                             vs={k: similarity(d, refs[k]) for k in ORDER},
                             vs_handwritten={k: similarity(d, hand[k]) for k in ORDER})
    data = dict(model=rp.MODEL.name, order=ORDER, layers=rp.LAYERS, corpora=corpora,
                matrices=matrices(refs), handwritten_only=matrices(hand),
                scaffolds=results, markers=mine(ids, pieces, routes, refs),
                method=dict(projection="router_probe.project Q8_0 embedding times F32 FFN norm gain "
                                       "and gate. Top 8 of 128, no context or router correction bias.",
                            similarity="Cosine between expert distributions and Jaccard between their "
                                       "top 8 IDs. Loop scores average within-layer comparisons at 6..17.",
                            sources="All 20 REF_PYTHON and starter-free REF_PROSE via router_probe.samples. "
                                    "Rust, Haskell, PostgreSQL and Clojure source here plus eight matched "
                                    "record schemas per language. Handwritten-only excludes generated sections.",
                            scaffolds="Original extraction on tasks 0..7. One system prompt plus unique "
                                      "structural user IDs excluding starter code.",
                            ranking="Original printable ASCII markers, 1..12 characters, verified via /tokenize. "
                                    "Loop layerwise language cosine minus prose. Code sorted by minimum "
                                    "descending, prose by maximum ascending. Strict unanimity, ID breaks ties."))
    (ROOT / "probe/cross_lang_router_results.json").write_text(json.dumps(data, indent=2, allow_nan=False)+"\n")
    write_report(data)


if __name__ == "__main__":
    main()

