//! Minimal headless Tauri v2 runtime shim for Cargo-based benchmark grading.
//!
//! Provides `State<'a, T>`, `Channel<T>`, `AppHandle`, and `assert_send_future`
//! mirroring Tauri v2 IPC ergonomics and `Send` command future bounds with zero GUI deps.

use std::fmt;
use std::future::Future;
use std::ops::Deref;
use std::sync::{Arc, Mutex};

pub struct State<'a, T>(pub &'a T);

impl<'a, T> Copy for State<'a, T> {}

impl<'a, T> Clone for State<'a, T> {
    fn clone(&self) -> Self { *self }
}

impl<'a, T> State<'a, T> {
    pub fn inner(&self) -> &'a T { self.0 }
}

impl<'a, T> Deref for State<'a, T> {
    type Target = T;
    fn deref(&self) -> &Self::Target { self.0 }
}

pub struct Channel<T> {
    tx: Arc<Mutex<Vec<T>>>,
}

impl<T> Clone for Channel<T> {
    fn clone(&self) -> Self { Self { tx: Arc::clone(&self.tx) } }
}

impl<T> Default for Channel<T> {
    fn default() -> Self { Self::new() }
}

impl<T: fmt::Debug> fmt::Debug for Channel<T> {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("Channel").finish_non_exhaustive()
    }
}

impl<T> Channel<T> {
    pub fn new() -> Self { Self { tx: Arc::new(Mutex::new(Vec::new())) } }

    pub fn send(&self, val: T) -> Result<(), String> {
        self.tx.lock().map_err(|_| "channel mutex poisoned".to_string())?.push(val);
        Ok(())
    }

    pub fn collected(&self) -> Vec<T>
    where
        T: Clone,
    {
        self.tx.lock().map(|g| g.clone()).unwrap_or_default()
    }
}

#[derive(Clone, Debug, Default)]
pub struct AppHandle {
    events: Arc<Mutex<Vec<(String, serde_json::Value)>>>,
}

impl AppHandle {
    pub fn new() -> Self { Self { events: Arc::new(Mutex::new(Vec::new())) } }

    pub fn emit<S: serde::Serialize>(&self, event: &str, payload: S) -> Result<(), String> {
        let val = serde_json::to_value(payload).map_err(|e| e.to_string())?;
        self.events.lock().map_err(|_| "app handle mutex poisoned".to_string())?.push((event.to_string(), val));
        Ok(())
    }

    pub fn emitted(&self) -> Vec<(String, serde_json::Value)> {
        self.events.lock().map(|g| g.clone()).unwrap_or_default()
    }
}

/// Enforces Tauri v2's `Send` bound on `async #[tauri::command]` futures.
pub fn assert_send_future<F: Future + Send>(f: F) -> F { f }
