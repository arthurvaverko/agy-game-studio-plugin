# Capacitor Android APK Packaging & Release Playbook

How to package any Vite/WebGL/Three.js game into a fullscreen, installable Android `.apk` and distribute it via GitHub Releases.

## 1. Web Build Requirements for Android WebView

- **Relative Asset Base**: Set `base: "./"` in `vite.config.ts` and load all runtime assets with relative `./assets/...` paths (never leading `/assets/...`), so Capacitor's bundled WebView resolves every texture and `.glb` cleanly offline.
- **Touch & Viewport Hardening**:
  - Set `<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover" />`.
  - Apply `touch-action: none; user-select: none; -webkit-touch-callout: none;` on `html, body` to disable browser pinch-zoom and long-press menus.
  - Detect touch devices (`"ontouchstart" in window || navigator.maxTouchPoints > 0 || matchMedia("(pointer: coarse)").matches`) and support `?mobile=1` query param for desktop browser QA of the mobile HUD.

## 2. Capacitor 6 Android Setup

1. Install and initialize Capacitor in the web project:
   ```bash
   npm install @capacitor/core @capacitor/android
   npm install -D @capacitor/cli
   npx cap init "<App Name>" "<com.studio.appname>" --web-dir dist
   npx cap add android
   ```
2. Configure `android/app/src/main/AndroidManifest.xml` with `android:screenOrientation="sensorLandscape"` (for landscape action games) and enable fullscreen immersive mode in `MainActivity.java` via `WindowInsetsControllerCompat`.
3. Add a single repeatable npm script to `package.json`:
   ```json
   "build:apk": "npm run build && npx cap sync android && cd android && ./gradlew assembleDebug"
   ```

## 3. Deterministic Build & GitHub Release Distribution

- Requires OpenJDK 17 (`JAVA_HOME`) and Android SDK 34/35 (`ANDROID_HOME`):
  ```bash
  JAVA_HOME=/opt/homebrew/opt/openjdk@17 \
  ANDROID_HOME=/opt/homebrew/share/android-commandlinetools \
  npm run build:apk
  ```
- Copy `android/app/build/outputs/apk/debug/app-debug.apk` to `<AppName>.apk` at the repo root (or release folder).
- Publish for one-tap mobile download via GitHub Releases:
  ```bash
  gh release create v1.0.0 <AppName>.apk --title "v1.0.0" --notes "..."
  # Or update an existing release asset:
  gh release upload v1.0.0 <AppName>.apk --clobber
  ```
- Provide the Studio Head the direct download URL: `https://github.com/<owner>/<repo>/releases/download/vX.Y.Z/<AppName>.apk`.
