import 'package:material_ui/material_ui.dart';
import 'package:flutter_svg/flutter_svg.dart';

import '../core/theme/app_colors.dart';
import '../core/theme/tokens.dart';
import '../core/routing/session.dart';

export 'package:material_ui/material_ui.dart';

export '../core/theme/app_colors.dart';
export '../core/theme/tokens.dart';
part 'widgets/controls.dart';
part '../shared/layouts/travel_page.dart';

class TravelText extends StatelessWidget {
  const TravelText(this.text, {super.key});
  final String text;
  @override
  Widget build(BuildContext context) {
    final session = Session.of(context);
    if (session.id == 'b05') {
      if (text == '5') return Text(session.days.toString());
      if (text == '5 days · 4 nights') {
        return Text(
          'DAYS days · NIGHTS nights'
              .replaceFirst('DAYS', session.days.toString())
              .replaceFirst('NIGHTS', (session.days - 1).toString()),
        );
      }
    }
    return Text(text);
  }
}

class TravelIcon extends StatelessWidget {
  const TravelIcon(
    this.name, {
    super.key,
    this.size = 24,
    this.color,
    this.filled = false,
  });
  final String name;
  final double size;
  final Color? color;
  final bool filled;
  @override
  Widget build(BuildContext context) {
    if (name == 'progress_activity') {
      return SizedBox.square(
        dimension: size,
        child: CircularProgressIndicator(strokeWidth: 2, color: color),
      );
    }
    return ExcludeSemantics(
      child: SizedBox.square(
        dimension: size,
        child: FittedBox(
          child: Text(
            name,
            softWrap: false,
            style: TextStyle(
              fontFamily: 'Symbols',
              fontSize: size,
              height: 1,
              letterSpacing: 0,
              fontWeight: FontWeight.w400,
              color: color,
              fontFeatures: const [FontFeature.enable('liga')],
              fontVariations: [FontVariation('FILL', filled ? 1 : 0)],
            ),
          ),
        ),
      ),
    );
  }
}

class TravelImage extends StatelessWidget {
  const TravelImage(
    this.path, {
    super.key,
    this.width,
    this.height,
    this.label,
    this.pulse = false,
  });
  final String path;
  final double? width, height;
  final String? label;
  final bool pulse;
  @override
  Widget build(BuildContext context) {
    final logo = path.startsWith('brand');
    final file = 'assets/$path';
    Widget child = path.endsWith('.svg')
        ? SizedBox(
            width: width ?? double.infinity,
            height: height ?? 112,
            child: SvgPicture.asset(
              file,
              semanticsLabel: label,
              width: width ?? double.infinity,
              height: height ?? 112,
              fit: BoxFit.cover,
            ),
          )
        : Image.asset(
            file,
            semanticLabel: label,
            width: width ?? double.infinity,
            height: height,
            fit: logo ? BoxFit.contain : BoxFit.cover,
            cacheWidth: logo ? 300 : 960,
          );
    if (logo) {
      child = GestureDetector(
        onLongPress: () => Session.of(context).act('directory'),
        child: child,
      );
    }
    if (!pulse || MediaQuery.disableAnimationsOf(context)) return child;
    return TweenAnimationBuilder<double>(
      tween: Tween(begin: .68, end: 1),
      duration: const Duration(milliseconds: 880),
      curve: Curves.easeOutBack,
      builder: (context, v, child) => Transform.scale(scale: v, child: child),
      child: child,
    );
  }
}

class TravelPanel extends StatelessWidget {
  const TravelPanel({
    super.key,
    required this.children,
    this.flex = const [],
    this.spans = const [],
    this.columns = 0,
    this.gap = 0,
    this.radius = 0,
    this.padding,
    this.margin,
    this.width,
    this.minHeight,
    this.fraction,
    this.background,
    this.ink,
    this.border,
    this.side,
    this.style,
    this.weight,
    this.overlay,
    this.horizontal = false,
    this.wrap = false,
    this.rail = false,
    this.center = false,
    this.middle = false,
    this.between = false,
    this.end = false,
    this.stretch = false,
    this.shadow = false,
    this.heading = false,
    this.viewport = false,
    this.messages = false,
    this.article = false,
  });
  final List<Widget> children;
  final List<int> flex, spans;
  final int columns;
  final double gap, radius;
  final double? width, minHeight, fraction;
  final EdgeInsets? padding, margin;
  final Color? background, ink, border;
  final String? side;
  final TextStyle? style;
  final FontWeight? weight;
  final Alignment? overlay;
  final bool horizontal,
      wrap,
      rail,
      center,
      middle,
      between,
      end,
      stretch,
      shadow,
      heading,
      viewport,
      messages,
      article;

  Widget _content(BuildContext context) {
    final items = [
      ...children,
      if (messages)
        for (final message in Session.of(context).messages)
          Align(
            alignment: Alignment.centerRight,
            child: TravelPanel(
              background: AppColors.primary,
              ink: AppColors.white,
              radius: Corners.lg,
              padding: const EdgeInsets.all(Space.md),
              children: [Text(message)],
            ),
          ),
    ];
    if (items.isEmpty) return const SizedBox.shrink();
    if (rail) {
      return SingleChildScrollView(
        scrollDirection: Axis.horizontal,
        child: Row(spacing: gap, children: items),
      );
    }
    if (wrap) {
      return Wrap(
        spacing: gap,
        runSpacing: gap,
        crossAxisAlignment: WrapCrossAlignment.center,
        children: items,
      );
    }
    if (columns > 0) {
      return LayoutBuilder(
        builder: (context, c) {
          final cell = (c.maxWidth + gap) / columns;
          return Wrap(
            spacing: gap,
            runSpacing: gap,
            children: [
              for (final (i, item) in items.indexed)
                SizedBox(
                  width: (cell * (spans.isEmpty ? 1 : spans[i]) - gap - .02)
                      .clamp(0, c.maxWidth),
                  child: item,
                ),
            ],
          );
        },
      );
    }
    final main = between
        ? MainAxisAlignment.spaceBetween
        : middle
        ? MainAxisAlignment.center
        : end
        ? MainAxisAlignment.end
        : MainAxisAlignment.start;
    final cross = center
        ? CrossAxisAlignment.center
        : end
        ? CrossAxisAlignment.end
        : CrossAxisAlignment.start;
    if (horizontal) {
      return LayoutBuilder(
        builder: (context, c) {
          if (!c.hasBoundedWidth) {
            return Row(
              mainAxisSize: MainAxisSize.min,
              spacing: gap,
              children: items,
            );
          }
          return Row(
            mainAxisSize: stretch || between
                ? MainAxisSize.max
                : MainAxisSize.min,
            mainAxisAlignment: main,
            crossAxisAlignment: cross,
            spacing: gap,
            children: [
              for (final (i, item) in items.indexed)
                if (flex[i] == 2)
                  Expanded(child: item)
                else if (flex[i] == 1)
                  Flexible(child: item)
                else
                  item,
            ],
          );
        },
      );
    }
    Alignment? position(Widget item) => switch (item) {
      TravelButton b => b.child.overlay,
      TravelPanel p => p.overlay,
      _ => null,
    };
    final layers = items.where((e) => position(e) != null).toList();
    final content = Column(
      mainAxisSize: MainAxisSize.min,
      mainAxisAlignment: main,
      crossAxisAlignment: cross,
      spacing: gap,
      children: items.where((e) => !layers.contains(e)).toList(),
    );
    if (layers.isEmpty) return content;
    return Stack(
      children: [
        content,
        for (final e in layers)
          Positioned.fill(
            child: Padding(
              padding: const EdgeInsets.all(Space.sm),
              child: Align(alignment: position(e)!, child: e),
            ),
          ),
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    final stroke = BorderSide(color: border ?? AppColors.border);
    final outline = switch (side) {
      'b' => Border(bottom: stroke),
      't' => Border(top: stroke),
      'r' => Border(right: stroke),
      'l' => Border(left: stroke),
      _ => border == null ? null : Border.fromBorderSide(stroke),
    };
    final minimum = viewport ? _Viewport.of(context) : minHeight ?? 0;
    Widget result = Container(
      width: width ?? (stretch ? double.infinity : null),
      constraints: BoxConstraints(minHeight: minimum),
      margin: margin,
      padding: padding,
      clipBehavior: radius > 0 ? Clip.antiAlias : Clip.none,
      decoration: BoxDecoration(
        color: background,
        border: outline,
        borderRadius: radius > 0 ? BorderRadius.circular(radius) : null,
        boxShadow: shadow
            ? const [
                BoxShadow(
                  color: Color(0x10073B66),
                  blurRadius: 6,
                  offset: Offset(0, 2),
                ),
              ]
            : null,
      ),
      child: DefaultTextStyle.merge(
        style: (style ?? const TextStyle()).copyWith(
          fontFamily: heading ? 'Urbanist' : null,
          fontWeight: weight,
          color: ink,
        ),
        textAlign: center ? TextAlign.center : null,
        child: _content(context),
      ),
    );
    if (fraction != null) {
      result = FractionallySizedBox(
        widthFactor: fraction,
        alignment: Alignment.centerLeft,
        child: result,
      );
    }
    if (article) result = RepaintBoundary(child: result);
    return result;
  }
}

class TravelTable extends StatelessWidget {
  const TravelTable(this.rows, {super.key});
  final List<List<Widget>> rows;
  @override
  Widget build(BuildContext context) => SingleChildScrollView(
    scrollDirection: Axis.horizontal,
    child: Table(
      defaultColumnWidth: const FixedColumnWidth(185),
      defaultVerticalAlignment: TableCellVerticalAlignment.middle,
      children: [for (final cells in rows) TableRow(children: cells)],
    ),
  );
}
