#!/bin/bash
# One-time setup for smol-stitch on a Mac.
#   ./install.sh        then follow the prompts
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 isn't installed. macOS will offer to install it now (the"
  echo "Command Line Tools). Click Install, wait for it to finish, then run"
  echo "./install.sh again."
  xcode-select --install 2>/dev/null || true
  exit 1
fi

python3 - <<'PY' || { echo "Python 3.9 or newer is needed. Install it from python.org."; exit 1; }
import sys
sys.exit(0 if sys.version_info >= (3, 9) else 1)
PY

bin_dir="$HOME/.local/bin"
mkdir -p "$bin_dir"
ln -sf "$here/smol-stitch" "$bin_dir/smol-stitch"
echo "Linked smol-stitch into $bin_dir"

case ":$PATH:" in
  *":$bin_dir:"*) ;;
  *)
    profile="$HOME/.zshrc"
    line='export PATH="$HOME/.local/bin:$PATH"'
    if ! grep -qsF "$line" "$profile"; then
      printf '\n# added by smol-stitch install.sh\n%s\n' "$line" >> "$profile"
      echo "Added ~/.local/bin to your PATH in $profile (open a new Terminal window to use it)."
    fi
    export PATH="$bin_dir:$PATH"
    ;;
esac

"$here/smol-stitch" setup
