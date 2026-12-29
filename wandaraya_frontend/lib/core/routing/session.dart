import 'package:material_ui/material_ui.dart';

import 'screens.dart';

Duration motion(BuildContext context, int ms) =>
    Duration(milliseconds: MediaQuery.disableAnimationsOf(context) ? 0 : ms);

class Session extends InheritedNotifier<TravelSession> {
  const Session({super.key, required TravelSession state, required super.child})
    : super(notifier: state);
  static TravelSession of(BuildContext context) =>
      context.dependOnInheritedWidgetOfExactType<Session>()!.notifier!;
}

class TravelSession extends ChangeNotifier {
  TravelSession(this.id, this.showDirectory, this.notice);
  String id;
  final VoidCallback showDirectory;
  final ValueChanged<String> notice;
  static const tabs = {'c01', 'c02', 'k01', 'h01', 'h05'};
  final history = <String>[];
  final draft = TextEditingController();
  final messages = <String>[];
  final choices = <String, bool>{};
  final groups = <String, String>{};
  final removed = <String>[];
  int days = 5;
  bool reveal = false;
  String keyFor(int index) => '$id-$index';
  void go(String target, {bool replace = false}) {
    if (!screens.containsKey(target) || target == id) return;
    if (tabs.contains(target) || target == 'a02') {
      history.clear();
    } else if (!replace && id != 'a01') {
      history.add(id);
    }
    reveal = false;
    id = target;
    notifyListeners();
  }

  void act(
    String action, {
    int control = 0,
    int group = 0,
    bool selected = false,
  }) {
    if (screens.containsKey(action)) {
      go(action);
      return;
    }
    final key = keyFor(control);
    switch (action) {
      case 'directory':
        showDirectory();
        return;
      case 'back':
        go(
          history.isEmpty
              ? (id.startsWith('a') ? 'a02' : 'c01')
              : history.removeLast(),
          replace: true,
        );
        return;
      case 'logout':
        messages.clear();
        draft.clear();
        removed.clear();
        groups.clear();
        days = 5;
        choices.clear();
        go('a02');
        return;
      case 'plus':
        if (days < 30) days++;
      case 'minus':
        if (days > 1) days--;
      case 'pick':
      case 'budget':
        final groupKey = '$id-$group';
        for (final entry in groups.entries) {
          if (entry.value == groupKey) choices[entry.key] = false;
        }
        groups[key] = groupKey;
        choices[key] = true;
      case 'toggle':
      case 'vote':
      case 'save':
        choices[key] = !selected;
      case 'reset':
        groups.removeWhere((k, v) => k.startsWith('$id-'));
        choices.removeWhere((k, v) => k.startsWith('$id-'));
      case 'remove':
        removed.add(key);
      case 'undo':
        if (removed.isNotEmpty) removed.removeLast();
      case 'reveal':
        reveal = !reveal;
      case 'mention':
        draft.text = '@WANDARAYA ';
      case 'send':
        if (draft.text.trim().isEmpty) return;
        messages.add(draft.text.trim());
        draft.clear();
        final next = const {
          'k03': 'k04',
          'k04': 'k05',
          'k05': 'k06',
          'k06': 'k07',
          'k07': 'k08',
          'k08': 'k09',
          'k11': 'k12',
          'k13': 'k14',
          'k35': 'k03',
        }[id];
        if (next != null) {
          go(next);
          return;
        }
      case 'read':
        notice('Notifications marked as read');
      case 'city':
        go('b02');
        return;
      case 'edit':
        go(id == 'h05' ? 'b01' : 'b02');
        return;
      default:
        notice('Design preview only');
    }
    notifyListeners();
  }

  @override
  void dispose() {
    draft.dispose();
    super.dispose();
  }
}
