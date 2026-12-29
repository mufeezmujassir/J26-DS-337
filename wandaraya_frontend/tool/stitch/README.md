# WANDARAYA native Flutter screens

Run the app with `flutter run` from wandaraya_frontend. The screens are Dart widgets. Flutter needs neither Node nor the original Stitch folder at runtime.

Scroll below the Welcome or Profile screen and tap **Browse all screens** to search by screen ID or name. Long-press the brand image for the same menu. Use sample information in forms. Actions and sample messages stay in memory. The prototype does not authenticate users, call the planner, or publish anything.

## Updating designs

The offline generator reads the sibling `stitch_wandaraya_travel_design_system` folder without modifying it. It regenerates feature and admin screen files, theme tokens, the screen registry and vector illustrations. Changes to those generated files will be overwritten. Keep shared behavior in lib/design_system, lib/shared and lib/core/routing/session.dart. If exported control order changes, update routes.js.

```powershell
npm ci --prefix tool/stitch
node tool/stitch/native.cjs
dart format lib/features lib/admin lib/core/theme lib/core/routing
flutter analyze --no-pub lib test
flutter test --no-pub
```

Run `flutter test --no-pub --dart-define=CAPTURE=true` to save rendered layouts to build/<screen-id>.png. The tests check rendering and navigation. They do not establish pixel equivalence to the source.

## Assets

The bundled logo comes from the original Stitch logo folder. Inter, Urbanist, Noto Sans Sinhala and Material Symbols Outlined are bundled locally with their license files. The unavailable Google-hosted photos are represented by the local tea-country image and SVG illustrations. Replace the image mapping in native.cjs when the original photos are available.
