part of '../../design_system/travel.dart';

class _Viewport extends InheritedWidget {
  const _Viewport(this.height, {required super.child});
  final double height;
  static double of(BuildContext c) =>
      c.dependOnInheritedWidgetOfExactType<_Viewport>()!.height;
  @override
  bool updateShouldNotify(_Viewport oldWidget) => height != oldWidget.height;
}

class TravelPage extends StatelessWidget {
  const TravelPage(
    this.id, {
    super.key,
    required this.body,
    this.header,
    this.footer,
  });
  final String id;
  final Widget body;
  final Widget? header, footer;
  @override
  Widget build(BuildContext context) {
    final wide = id.length == 4 || id.startsWith('i') && id != 'i01';
    final directory = ['a02', 'h05', 'i02'].contains(id);
    return SafeArea(
      child: LayoutBuilder(
        builder: (context, c) {
          final width = wide
              ? (id.endsWith('t') ? 768.0 : 1280.0)
              : c.maxWidth.clamp(0.0, 520.0);
          final compact = c.maxHeight < 520;
          Widget page = DefaultTextStyle(
            style: TypeScale.bodyMd.copyWith(
              fontFamily: 'Inter',
              fontFamilyFallback: const ['Sinhala'],
              color: AppColors.text,
            ),
            child: Column(
              children: [
                if (!compact && header != null) header!,
                Expanded(
                  child: LayoutBuilder(
                    builder: (context, area) => SingleChildScrollView(
                      key: PageStorageKey(id),
                      keyboardDismissBehavior:
                          ScrollViewKeyboardDismissBehavior.onDrag,
                      child: Column(
                        children: [
                          if (compact && header != null) header!,
                          _Viewport(area.maxHeight, child: body),
                          if (directory)
                            TextButton.icon(
                              onPressed: () =>
                                  Session.of(context).act('directory'),
                              icon: const TravelIcon('grid_view', size: 18),
                              label: const Text('Browse all screens'),
                            ),
                          if (compact && footer != null) footer!,
                        ],
                      ),
                    ),
                  ),
                ),
                if (!compact && footer != null) footer!,
              ],
            ),
          );
          page = SizedBox(width: width, height: c.maxHeight, child: page);
          return Center(
            child: width > c.maxWidth
                ? SingleChildScrollView(
                    scrollDirection: Axis.horizontal,
                    child: page,
                  )
                : page,
          );
        },
      ),
    );
  }
}
