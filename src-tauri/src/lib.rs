use std::process::{Command, Child};
use std::sync::{Mutex, OnceLock};
use std::thread;
use std::time::Duration;
use std::path::PathBuf;
use std::net::TcpStream;

static BACKEND_PROCESS: OnceLock<Mutex<Option<Child>>> = OnceLock::new();

fn backend_slot() -> &'static Mutex<Option<Child>> {
  BACKEND_PROCESS.get_or_init(|| Mutex::new(None))
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
  tauri::Builder::default()
    .setup(|app| {
      start_backend_server();

      if cfg!(debug_assertions) {
        app.handle().plugin(
          tauri_plugin_log::Builder::default()
            .level(log::LevelFilter::Info)
            .build(),
        )?;
      }

      Ok(())
    })
    .build(tauri::generate_context!())
    .expect("error while building tauri application")
    .run(|_app, event| {
      if matches!(event, tauri::RunEvent::Exit) {
        stop_backend_server();
      }
    });
}

fn port_in_use(port: u16) -> bool {
  TcpStream::connect(("127.0.0.1", port)).is_ok()
}

fn start_backend_server() {
  thread::spawn(|| {
    if port_in_use(3000) {
      log::info!("Backend already listening on 127.0.0.1:3000; skipping duplicate spawn.");
      return;
    }

    let install_dir = find_install_dir();

    let mut python_paths: Vec<PathBuf> = if cfg!(windows) {
      vec![
        install_dir.join("venv/Scripts/python.exe"),
        PathBuf::from("python"),
      ]
    } else {
      vec![
        install_dir.join("venv/bin/python3"),
        install_dir.join("venv/bin/python"),
        PathBuf::from("/opt/luna-ai/venv/bin/python3"),
        PathBuf::from("/opt/luna-os/venv/bin/python3"),
        PathBuf::from("python3"),
        PathBuf::from("python"),
      ]
    };

    if let Ok(home) = std::env::var("HOME") {
      python_paths.insert(2, PathBuf::from(format!("{}/.local/share/luna-ai/venv/bin/python3", home)));
    }

    for python_path in python_paths.iter() {
      let cmd_str = python_path.to_string_lossy().to_string();

      match Command::new(&cmd_str)
        .arg("-m")
        .arg("uvicorn")
        .arg("backend.main:app")
        .arg("--host")
        .arg("127.0.0.1")
        .arg("--port")
        .arg("3000")
        .arg("--log-level")
        .arg("info")
        .current_dir(&install_dir)
        .env("PYTHONUNBUFFERED", "1")
        .spawn()
      {
        Ok(mut child) => {
          thread::sleep(Duration::from_millis(800));
          match child.try_wait() {
            Ok(Some(status)) => {
              eprintln!("Candidate '{}' exited early with status {}", cmd_str, status);
              continue;
            }
            Ok(None) | Err(_) => {
              if let Ok(mut guard) = backend_slot().lock() {
                *guard = Some(child);
              }
              return;
            }
          }
        }
        Err(_) => continue,
      }
    }

    eprintln!("Failed to start backend from: {:?}", install_dir);
  });
}

fn find_install_dir() -> PathBuf {
  if let Ok(exe) = std::env::current_exe() {
    if let Some(parent) = exe.parent() {
      if let Some(parent) = parent.parent() {
        if let Some(parent) = parent.parent() {
          if parent.join("backend").exists() {
            return parent.to_path_buf();
          }
        }
      }
    }
  }

  if let Ok(home) = std::env::var("HOME") {
    for rel in [".local/share/luna-ai", ".local/opt/luna-os"] {
      let user_dir = PathBuf::from(format!("{}/{}", home, rel));
      if user_dir.exists() {
        return user_dir;
      }
    }
  }

  for sys_path in ["/opt/luna-ai", "/opt/luna-os"] {
    let sys_dir = PathBuf::from(sys_path);
    if sys_dir.exists() {
      return sys_dir;
    }
  }

  PathBuf::from(".")
}

fn stop_backend_server() {
  if let Ok(mut guard) = backend_slot().lock() {
    if let Some(mut child) = guard.take() {
      let _ = child.kill();
      let _ = child.wait();
    }
  }
}
