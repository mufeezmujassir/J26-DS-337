part of '../travel.dart';

class TravelTabs extends StatelessWidget {
  const TravelTabs(this.current, {super.key});
  final String current;
  static const destinations = [
    ('c01', 'Home', 'home'),
    ('c02', 'Explore', 'explore'),
    ('k01', 'Chats', 'chat_bubble'),
    ('h01', 'Trips', 'luggage'),
    ('h05', 'Profile', 'person'),
  ];
  @override
  Widget build(BuildContext context) => TravelPanel(
    columns: 5,
    stretch: true,
    padding: const EdgeInsets.symmetric(
      horizontal: Space.sm,
      vertical: Space.xs,
    ),
    background: AppColors.surface,
    border: AppColors.border,
    side: 't',
    children: [
      for (final (id, title, icon) in destinations)
        TravelButton(
          id,
          control: -1,
          group: -1,
          selected: id == current,
          child: TravelPanel(
            center: true,
            middle: true,
            gap: Space.xs,
            minHeight: Space.touchTarget,
            radius: Corners.md,
            ink: id == current ? AppColors.primary : AppColors.muted,
            children: [
              TravelIcon(icon, size: 22, filled: id == current),
              Text(title, style: TypeScale.labelSm),
            ],
          ),
        ),
    ],
  );
}

class TravelButton extends StatelessWidget {
  const TravelButton(
    this.action, {
    super.key,
    required this.control,
    required this.group,
    required this.child,
    this.label,
    this.selected = false,
  });
  final String action;
  final int control, group;
  final TravelPanel child;
  final String? label;
  final bool selected;
  @override
  Widget build(BuildContext context) {
    final session = Session.of(context);
    final key = session.keyFor(control);
    final single = action == 'pick' || action == 'budget';
    final active =
        session.choices[key] ??
        (selected &&
            (!single || !session.groups.containsValue('${session.id}-$group')));
    if (session.removed.contains(key)) return const SizedBox.shrink();
    final radius = BorderRadius.circular(child.radius);
    return Semantics(
      button: true,
      label: label,
      selected: active,
      child: Material(
        type: MaterialType.transparency,
        child: InkWell(
          borderRadius: radius,
          onTap: () => session.act(
            action,
            control: control,
            group: group,
            selected: active,
          ),
          child: AnimatedContainer(
            duration: motion(context, 120),
            foregroundDecoration: BoxDecoration(
              borderRadius: radius,
              border: session.choices.containsKey(key)
                  ? Border.all(
                      color: active ? AppColors.aiAccent : AppColors.border,
                      width: 2,
                    )
                  : null,
              color: active && session.choices.containsKey(key)
                  ? const Color(0x2819a7a0)
                  : null,
            ),
            child: Opacity(
              opacity: selected && !active ? 0.64 : 1,
              child: child,
            ),
          ),
        ),
      ),
    );
  }
}

class TravelField extends StatefulWidget {
  const TravelField({
    super.key,
    required this.kind,
    required this.initial,
    required this.hint,
    this.checked = false,
    this.composer = false,
  });
  final String kind, initial, hint;
  final bool checked, composer;
  @override
  State<TravelField> createState() => _TravelFieldState();
}

class _TravelFieldState extends State<TravelField> {
  late bool value = widget.checked;
  late double level = double.tryParse(widget.initial) ?? 50;
  @override
  Widget build(BuildContext context) {
    final s = Session.of(context);
    if (widget.kind == 'checkbox' || widget.kind == 'radio') {
      return SizedBox.square(
        dimension: 22,
        child: Checkbox(
          value: value,
          onChanged: (v) => setState(() => value = v!),
        ),
      );
    }
    if (widget.kind == 'range') {
      return Slider(
        value: level.clamp(0, 100),
        max: 100,
        onChanged: (v) => setState(() => level = v),
      );
    }
    final embedded =
        context.findAncestorWidgetOfExactType<TravelPanel>()?.horizontal ==
            true &&
        !widget.composer;
    return TextFormField(
      controller: widget.composer ? s.draft : null,
      initialValue: widget.composer ? null : widget.initial,
      obscureText: widget.kind == 'password' && !s.reveal,
      maxLines: widget.kind == 'textarea' ? 3 : 1,
      keyboardType: switch (widget.kind) {
        'email' => TextInputType.emailAddress,
        'number' => TextInputType.number,
        _ => TextInputType.text,
      },
      style: TypeScale.bodyMd.copyWith(color: AppColors.text),
      onFieldSubmitted: widget.composer ? (_) => s.act('send') : null,
      decoration: InputDecoration(
        isDense: true,
        hintText: widget.hint,
        hintStyle: TypeScale.bodyMd.copyWith(color: AppColors.muted),
        filled: !embedded,
        fillColor: widget.composer ? AppColors.background : AppColors.surface,
        contentPadding: EdgeInsets.symmetric(
          vertical: 13,
          horizontal: embedded ? 0 : 12,
        ),
        border: embedded
            ? InputBorder.none
            : OutlineInputBorder(
                borderRadius: BorderRadius.circular(Corners.md),
              ),
        enabledBorder: embedded
            ? InputBorder.none
            : OutlineInputBorder(
                borderSide: const BorderSide(color: AppColors.border),
                borderRadius: BorderRadius.circular(Corners.md),
              ),
      ),
    );
  }
}

class TravelSelect extends StatefulWidget {
  const TravelSelect(this.values, {super.key});
  final List<String> values;
  @override
  State<TravelSelect> createState() => _TravelSelectState();
}

class _TravelSelectState extends State<TravelSelect> {
  late String choice = widget.values.first;
  @override
  Widget build(BuildContext context) => DropdownButton<String>(
    value: choice,
    isExpanded: true,
    items: [
      for (final s in widget.values) DropdownMenuItem(value: s, child: Text(s)),
    ],
    onChanged: (v) => setState(() => choice = v!),
  );
}
