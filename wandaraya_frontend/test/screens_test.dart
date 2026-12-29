import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:wandaraya_frontend/app.dart';
import 'package:wandaraya_frontend/core/routing/screens.dart';
import 'package:wandaraya_frontend/design_system/travel.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  setUpAll(() async {
    for (final entry in {
      'Inter': 'inter',
      'Urbanist': 'urbanist',
      'Symbols': 'icons',
      'Sinhala': 'noto-sans-sinhala',
    }.entries) {
      final loader = FontLoader(entry.key)
        ..addFont(rootBundle.load('assets/fonts/${entry.value}.ttf'));
      await loader.load();
    }
  });
  testWidgets(
    'Splash opens welcome and login, then main tabs navigate both ways',
    (tester) async {
      tester.view.devicePixelRatio = 1;
      tester.view.physicalSize = const Size(390, 884);
      await tester.pumpWidget(const WandarayaApp());
      await tester.pump(const Duration(seconds: 2));
      await tester.pumpAndSettle();
      Future<void> follow(String target) async {
        final button = find
            .byWidgetPredicate((w) => w is TravelButton && w.action == target)
            .first;
        await tester.ensureVisible(button);
        await tester.tap(button);
        await tester.pumpAndSettle();
        expect(tester.widget<TravelPage>(find.byType(TravelPage)).id, target);
      }

      for (final id in [
        'a04',
        'a09',
        'b01',
        'c01',
        'c02',
        'k01',
        'h01',
        'h05',
        'c01',
      ]) {
        await follow(id);
      }
    },
  );
  testWidgets('Screen directory opens a selected layout', (tester) async {
    await tester.pumpWidget(const WandarayaApp(start: 'a02'));
    final menu = find.text('Browse all screens');
    await tester.ensureVisible(menu);
    await tester.tap(menu);
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField), 'k03');
    await tester.pumpAndSettle();
    await tester.tap(find.text(screens['k03']!.$1));
    await tester.pumpAndSettle();
    expect(tester.widget<TravelPage>(find.byType(TravelPage)).id, 'k03');
    await tester.enterText(find.byType(TextField), 'Plan a tea country trip');
    await tester.tap(
      find.byWidgetPredicate((w) => w is TravelButton && w.action == 'send'),
    );
    await tester.pumpAndSettle();
    expect(find.text('Plan a tea country trip'), findsOneWidget);
    expect(tester.widget<TravelPage>(find.byType(TravelPage)).id, 'k04');
  });
  for (final id in screens.keys) {
    testWidgets('layout $id', (tester) async {
      tester.view.devicePixelRatio = 1;
      tester.view.physicalSize = Size(
        id.endsWith('d') || id.startsWith('i')
            ? 1440
            : id.endsWith('t')
            ? 768
            : 390,
        884,
      );
      final key = GlobalKey();
      await tester.pumpWidget(
        RepaintBoundary(
          key: key,
          child: WandarayaApp(start: id),
        ),
      );
      await tester.pump(const Duration(milliseconds: 500));
      if (const bool.fromEnvironment('CAPTURE')) {
        await tester.runAsync(() async {
          final context = tester.element(find.byType(TravelPage));
          await Future.wait(
            tester
                .widgetList<Image>(find.byType(Image))
                .map(
                  (i) => precacheImage(
                    i.image,
                    context,
                    size: const Size(390, 884),
                  ),
                ),
          );
        });
        await tester.pump();
        await tester.runAsync(() async {
          final boundary =
              key.currentContext!.findRenderObject()! as RenderRepaintBoundary;
          final image = await boundary.toImage();
          final bytes = await image.toByteData(format: ui.ImageByteFormat.png);
          File('build/$id.png').writeAsBytesSync(bytes!.buffer.asUint8List());
          image.dispose();
        });
      }
      expect(tester.widget<TravelPage>(find.byType(TravelPage)).id, id);
      if (id.length == 3) {
        tester.view.physicalSize = const Size(360, 740);
        await tester.pump();
      }
      await tester.pumpWidget(const SizedBox());
    });
  }
}
