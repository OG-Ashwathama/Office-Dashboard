from pathlib import Path
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import urlopen
import webbrowser


PROJECT_DIR = Path(__file__).resolve().parent
PYTHON = PROJECT_DIR / ".venv" / "Scripts" / "python.exe"
APP_URL = "http://127.0.0.1:8001/"


def main():
    if not PYTHON.is_file():
        print("The application environment is missing. Run the installer first.")
        return 1

    migrate = subprocess.run([str(PYTHON), "manage.py", "migrate"], cwd=PROJECT_DIR)
    if migrate.returncode:
        return migrate.returncode

    server = subprocess.Popen(
        [str(PYTHON), "manage.py", "runserver", "127.0.0.1:8001", "--noreload"],
        cwd=PROJECT_DIR,
    )
    try:
        for _ in range(45):
            if server.poll() is not None:
                print("The local server stopped before it was ready. Port 8001 may already be in use.")
                return server.returncode or 1
            try:
                with urlopen(APP_URL, timeout=1):
                    webbrowser.open(APP_URL)
                    print(f"Office Dashboard is open at {APP_URL}")
                    return server.wait()
            except URLError:
                time.sleep(1)

        print(f"The dashboard did not respond in time. Try opening {APP_URL} manually.")
        return 1
    except KeyboardInterrupt:
        return 0
    finally:
        if server.poll() is None:
            server.terminate()
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()


if __name__ == "__main__":
    sys.exit(main())
