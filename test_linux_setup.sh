#!/usr/bin/env bash

# ---- config ----
VENV_DIR=".venv"
PYTHON_BIN="${PYTHON_BIN:-python3}"
REQUIRED_PIP_PKGS=("hidapi")
REQUIRED_IMPORT_NAMES=("hid")
TEST_SCRIPT="test_print_fnirsiusb.py"
MODULE_FILE="fnirsiusb.py"
# --------------

# Refuse to run unless sourced (using return test)
_sourced=0
(return 0 2>/dev/null) && _sourced=1
if [[ $_sourced -ne 1 ]]; then
  echo "ERROR: This script must be sourced."
  echo "Use: source test_linux_setup.sh"
  exit 1
fi
unset _sourced

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$here" || return 1

echo "== FNIRSI FNB48 Linux/WSL2 test setup =="
echo "Directory: $here"
echo

# 1) sanity checks
if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  echo "ERROR: '$PYTHON_BIN' not found. Install Python 3 first."
  return 1
fi

if [[ ! -f "$MODULE_FILE" ]]; then
  echo "ERROR: '$MODULE_FILE' not found in this directory."
  echo "Make sure fnirsiusb.py is here."
  return 1
fi

if [[ ! -f "$TEST_SCRIPT" ]]; then
  echo "WARNING: '$TEST_SCRIPT' not found in this directory."
  echo "You can still run your own script after setup."
fi

# 2) create or activate venv
if [[ ! -d "$VENV_DIR" ]]; then
  echo "Creating virtual environment in '$VENV_DIR'..."
  "$PYTHON_BIN" -m venv "$VENV_DIR" || { echo "ERROR: Failed to create venv."; return 1; }
else
  echo "Virtual environment '$VENV_DIR' already exists."
fi

# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate" || { echo "ERROR: Failed to activate venv."; return 1; }
echo "Activated venv: $(python -c 'import sys; print(sys.executable)')"
echo

# 3) upgrade pip tooling
echo "Upgrading pip/setuptools/wheel..."
if ! python -m pip install --upgrade pip setuptools wheel >/dev/null; then
  echo "ERROR: Failed to upgrade pip/setuptools/wheel."
  return 1
fi
echo "pip version: $(pip --version)"
echo

# 4) install/check required pip packages
echo "Checking Python dependencies..."
missing=()
for i in "${!REQUIRED_PIP_PKGS[@]}"; do
  pkg="${REQUIRED_PIP_PKGS[$i]}"
  import_name="${REQUIRED_IMPORT_NAMES[$i]}"
  if python -c "import ${import_name}" >/dev/null 2>&1; then
    echo "  OK: ${pkg} already installed"
  else
    missing+=("$pkg")
  fi
done

if (( ${#missing[@]} > 0 )); then
  echo
  echo "Installing missing packages: ${missing[*]}"
  if ! pip install "${missing[@]}"; then
    echo "ERROR: Failed to install: ${missing[*]}"
    return 1
  fi
else
  echo "All required pip packages present."
fi

echo
echo "== Python side looks ready. =="

# 5) print Linux-specific prerequisites (do NOT execute)
cat <<'EOF'

--- IMPORTANT LINUX / WSL2 NOTES (not auto-applied) ---

1) System libraries:
   Some distros need hidapi/libusb/udev libs installed via system package manager.
   Examples:

   Debian/Ubuntu/WSL default:
     sudo apt install libhidapi-hidraw0 libhidapi-libusb0 libhidapi-dev \
                      libudev-dev libusb-1.0-0-dev pkg-config build-essential

   Fedora:
     sudo dnf install hidapi hidapi-devel libusb1-devel systemd-devel pkgconf-pkg-config gcc

   Arch:
     sudo pacman -S hidapi libusb pkgconf base-devel

   If 'pip install hidapi' worked without compiler errors, you might already be good.

2) Permissions / udev:
   Hidapi needs access to TWO things:
   - /dev/hidrawX (raw HID data channel)
   - /dev/bus/usb/BBB/DDD (USB descriptor node, for enumeration/metadata)
   In WSL2 especially, you can get hidraw=666 and STILL fail as user
   unless the USB node is also world-readable.

   Create ONE udev rules file, e.g. /etc/udev/rules.d/99-fnirsi.rules:

     SUBSYSTEM=="hidraw", ATTRS{idVendor}=="2e3c", MODE="0666"
     SUBSYSTEM=="usb", ATTR{idVendor}=="2e3c", MODE="0666"

   Then reload rules and replug:

     sudo udevadm control --reload-rules
     sudo udevadm trigger
     # unplug/replug the FNB48 PC port

   If udev isn't really running on your distro/WSL, a temporary brute test is:
     sudo chmod a+rw /dev/hidraw*
     sudo chmod a+rw /dev/bus/usb/BBB/DDD

3) WSL2 caveat:
   WSL2 USB passthrough sometimes behaves weirdly.
   If enumeration works only under root, it's almost always the USB node perms.
   Fixing the udev USB rule above usually solves it.

--- HOW TO RUN THE TEST ---

With venv active (this script already activated it), run:

  python test_print_fnirsiusb.py

If you close the terminal, reactivate later with:

  source .venv/bin/activate
  python test_print_fnirsiusb.py

EOF

echo "Setup complete."
