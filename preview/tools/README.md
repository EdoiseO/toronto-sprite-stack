# Rebuild the README animations

Use Node.js with Playwright and Chromium, Python 3 with NumPy and Pillow, and the WebP command-line tool `webpmux`. Run from the repository root with the Python packages installed in a virtual environment.

```sh
npm install --no-save --no-package-lock playwright
npx playwright install chromium
python3 -m pip install numpy pillow
python3 preview/tools/build.py ../toronto-loops
```

Choose a new output directory. The script uses the checked-in clock assets offline, removes temporary frames, and verifies the cycle (20 seconds) and weather gallery (36 seconds). Review both WebPs before replacing the files in `preview/`. Set `CHROMIUM_PATH` to use an existing Chromium executable. System fonts and browser versions can affect the rendered pixels.
