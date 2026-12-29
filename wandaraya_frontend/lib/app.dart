import 'dart:async';

import 'package:material_ui/material_ui.dart';

import 'core/routing/screens.dart';
import 'core/routing/session.dart';
import 'core/theme/app_theme.dart';

class WandarayaApp extends StatelessWidget {
  const WandarayaApp({super.key, this.start = 'a01'});
  final String start;
  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'WANDARAYA',
    debugShowCheckedModeBanner: false,
    theme: AppTheme.light,
    home: Workspace(start),
  );
}

class Workspace extends StatefulWidget {
  const Workspace(this.start, {super.key});
  final String start;
  @override
  State<Workspace> createState() => _WorkspaceState();
}

class _WorkspaceState extends State<Workspace> {
  late final session = TravelSession(widget.start, directory, notice);
  Timer? timer;
  String? previous;
  @override
  void initState() {
    super.initState();
    session.addListener(refresh);
    schedule();
  }

  void refresh() {
    if (previous != session.id) {
      schedule();
      setState(() {});
    }
  }

  void schedule() {
    timer?.cancel();
    previous = session.id;
    final target = const {
      'a01': 'a02',
      'k05': 'k06',
      'k09': 'k10',
      'k10': 'k11',
      'k15': 'k16',
    }[previous];
    if (target != null) {
      timer = Timer(
        Duration(milliseconds: previous == 'a01' ? 1700 : 2700),
        () => session.go(target, replace: true),
      );
    }
  }

  @override
  void dispose() {
    timer?.cancel();
    session.dispose();
    super.dispose();
  }

  void notice(String s) => ScaffoldMessenger.of(context)
    ..hideCurrentSnackBar()
    ..showSnackBar(SnackBar(content: Text(s)));
  Future<void> directory() async {
    String filter = '';
    final result = await showModalBottomSheet<String>(
      context: context,
      useSafeArea: true,
      isScrollControlled: true,
      builder: (context) => FractionallySizedBox(
        heightFactor: .86,
        child: StatefulBuilder(
          builder: (context, update) {
            final matches = screens.entries
                .where((e) => e.value.$1.toLowerCase().contains(filter))
                .toList();
            return Column(
              children: [
                Padding(
                  padding: const EdgeInsets.all(16),
                  child: TextField(
                    decoration: const InputDecoration(
                      hintText: 'Find a screen by name or ID',
                    ),
                    onChanged: (s) => update(() => filter = s.toLowerCase()),
                  ),
                ),
                Expanded(
                  child: ListView.builder(
                    itemCount: matches.length,
                    itemBuilder: (context, i) => ListTile(
                      title: Text(matches[i].value.$1),
                      onTap: () => Navigator.pop(context, matches[i].key),
                    ),
                  ),
                ),
              ],
            );
          },
        ),
      ),
    );
    if (mounted && result != null) session.go(result);
  }

  @override
  Widget build(BuildContext context) {
    final w = MediaQuery.sizeOf(context).width;
    final id = session.id;
    final variant =
        id +
        (w >= 1280
            ? 'd'
            : w >= 768
            ? 't'
            : '');
    final key = screens.containsKey(variant) ? variant : id;
    return PopScope(
      canPop:
          session.history.isEmpty && const {'a01', 'a02', 'c01'}.contains(id),
      onPopInvokedWithResult: (didPop, _) {
        if (!didPop) session.act('back');
      },
      child: Scaffold(
        body: Session(
          state: session,
          child: AnimatedSwitcher(
            duration: motion(context, 240),
            switchInCurve: Curves.easeOutCubic,
            transitionBuilder: (child, a) => FadeTransition(
              opacity: a,
              child: SlideTransition(
                position: Tween(
                  begin: const Offset(0, .018),
                  end: Offset.zero,
                ).animate(a),
                child: child,
              ),
            ),
            child: KeyedSubtree(key: ValueKey(key), child: screens[key]!.$2),
          ),
        ),
      ),
    );
  }
}
