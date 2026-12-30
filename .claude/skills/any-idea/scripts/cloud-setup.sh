#!/bin/sh
# Local addition, not part of upstream any-idea.
# Cloud containers have no graphics card, so 3D pages come out blank in the default browser.
# This puts a launcher (headless browser, software 3D) where shoot.py already looks for one.
set -e
BROWSER=/opt/pw-browsers/chromium_headless_shell
[ -x "$BROWSER" ] || { echo "No $BROWSER here, nothing to set up."; exit 0; }
DIR="$HOME/.cache/ms-playwright/chromium_headless_shell-any-idea/linux"
mkdir -p "$DIR"
cat > "$DIR/chrome-headless-shell" <<EOF
#!/bin/sh
[ "\$(id -u)" -ne 0 ] || set -- --no-sandbox "\$@"
exec $BROWSER --use-angle=swiftshader --enable-unsafe-swiftshader "\$@"
EOF
chmod +x "$DIR/chrome-headless-shell"
echo "Launcher ready: $DIR/chrome-headless-shell"
