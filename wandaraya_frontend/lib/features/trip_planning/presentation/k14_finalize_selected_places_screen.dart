// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class K14FinalizeSelectedPlacesScreen extends StatelessWidget {
  const K14FinalizeSelectedPlacesScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "k14",
    body: TravelPanel(
      viewport: true,
      between: true,
      stretch: true,
      background: AppColors.background,
      children: [
        TravelPanel(
          gap: Space.md,
          stretch: true,
          padding: EdgeInsets.fromLTRB(
            Space.pageMargin,
            Space.lg,
            Space.pageMargin,
            Space.lg,
          ),
          children: [
            TravelPanel(
              gap: Space.md,
              stretch: true,
              padding: EdgeInsets.all(Space.lg),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              children: [
                TravelPanel(
                  horizontal: true,
                  center: true,
                  between: true,
                  stretch: true,
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      style: TypeScale.labelLg,
                      ink: AppColors.primary,
                      children: [TravelText("Finalized Destination Set")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.muted,
                      children: [TravelText("Lock must-visit stops")],
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.sm,
                  stretch: true,
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      between: true,
                      padding: EdgeInsets.all(Space.sm),
                      background: AppColors.background,
                      border: AppColors.border,
                      radius: Corners.md,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.onSurface,
                          children: [TravelText("1. Kandy Lake & Temple")],
                        ),
                        TravelPanel(
                          horizontal: true,
                          gap: Space.xs,
                          center: true,
                          style: TypeScale.labelMd,
                          ink: AppColors.primary,
                          flex: [0, 1],
                          children: [
                            TravelIcon("lock", size: 16),
                            TravelText("Locked"),
                          ],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      between: true,
                      padding: EdgeInsets.all(Space.sm),
                      background: AppColors.background,
                      border: AppColors.border,
                      radius: Corners.md,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.onSurface,
                          children: [
                            TravelText("2. Nine Arch Bridge & Tea Walk, Ella"),
                          ],
                        ),
                        TravelPanel(
                          horizontal: true,
                          gap: Space.xs,
                          center: true,
                          style: TypeScale.labelMd,
                          ink: AppColors.primary,
                          flex: [0, 1],
                          children: [
                            TravelIcon("lock", size: 16),
                            TravelText("Locked"),
                          ],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      between: true,
                      padding: EdgeInsets.all(Space.sm),
                      background: AppColors.background,
                      border: AppColors.border,
                      radius: Corners.md,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.onSurface,
                          children: [TravelText("3. Galle Dutch Fort")],
                        ),
                        TravelPanel(
                          horizontal: true,
                          gap: Space.xs,
                          center: true,
                          style: TypeScale.labelMd,
                          ink: AppColors.muted,
                          flex: [0, 1],
                          children: [
                            TravelIcon("lock_open", size: 16),
                            TravelText("Flexible"),
                          ],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      between: true,
                      padding: EdgeInsets.all(Space.sm),
                      background: AppColors.background,
                      border: AppColors.border,
                      radius: Corners.md,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.onSurface,
                          children: [TravelText("4. Weligama Bay Beach")],
                        ),
                        TravelPanel(
                          horizontal: true,
                          gap: Space.xs,
                          center: true,
                          style: TypeScale.labelMd,
                          ink: AppColors.muted,
                          flex: [0, 1],
                          children: [
                            TravelIcon("lock_open", size: 16),
                            TravelText("Flexible"),
                          ],
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  center: true,
                  stretch: true,
                  padding: EdgeInsets.all(Space.md),
                  background: AppColors.softAccent,
                  radius: Corners.md,
                  flex: [0, 1],
                  children: [
                    TravelIcon(
                      "verified_user",
                      size: 20,
                      color: AppColors.aiAccentText,
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.onSoftAccent,
                      children: [
                        TravelText(
                          "Group approval: 3/3 members ready. Confirming triggers route optimization.",
                        ),
                      ],
                    ),
                  ],
                ),
              ],
            ),
          ],
        ),
      ],
    ),
    header: TravelPanel(
      stretch: true,
      background: AppColors.surface,
      border: AppColors.border,
      side: "b",
      children: [
        TravelPanel(
          horizontal: true,
          gap: Space.sm,
          center: true,
          between: true,
          stretch: true,
          padding: EdgeInsets.fromLTRB(
            Space.pageMargin,
            Space.sm,
            Space.pageMargin,
            Space.sm,
          ),
          flex: [2, 0],
          children: [
            TravelPanel(
              horizontal: true,
              gap: Space.sm,
              center: true,
              flex: [0, 2],
              children: [
                TravelButton(
                  "k01",
                  control: 0,
                  group: 0,
                  label: "Back to Chats",
                  child: TravelPanel(
                    horizontal: true,
                    center: true,
                    middle: true,
                    width: Space.touchTarget,
                    minHeight: Space.touchTarget,
                    radius: Corners.full,
                    ink: AppColors.onSurface,
                    flex: [0],
                    children: [TravelIcon("arrow_back", size: 22)],
                  ),
                ),
                TravelPanel(
                  children: [
                    TravelPanel(
                      style: TypeScale.headlineSm,
                      ink: AppColors.primary,
                      heading: true,
                      children: [TravelText("Confirm Places")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.muted,
                      children: [
                        TravelText("Required before route optimization"),
                      ],
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              padding: EdgeInsets.fromLTRB(
                Space.sm,
                Space.xs,
                Space.sm,
                Space.xs,
              ),
              background: AppColors.softAccent,
              radius: Corners.full,
              style: TypeScale.labelMd,
              ink: AppColors.primary,
              children: [TravelText("4 stops")],
            ),
          ],
        ),
        TravelPanel(
          rail: true,
          gap: Space.xs,
          center: true,
          stretch: true,
          padding: EdgeInsets.fromLTRB(
            Space.pageMargin,
            Space.xs,
            Space.pageMargin,
            Space.xs,
          ),
          background: AppColors.surfaceVariant,
          border: AppColors.border,
          side: "t",
          children: [
            TravelButton(
              "k08",
              control: -1,
              group: 1,
              child: TravelPanel(
                padding: EdgeInsets.fromLTRB(
                  Space.sm,
                  Space.xs,
                  Space.sm,
                  Space.xs,
                ),
                background: AppColors.successContainer,
                radius: Corners.full,
                style: TypeScale.labelMd,
                ink: AppColors.successText,
                children: [TravelText("1. Brief ✓")],
              ),
            ),
            TravelIcon("chevron_right", size: 14, color: AppColors.muted),
            TravelButton(
              "k11",
              control: -1,
              group: 1,
              selected: true,
              child: TravelPanel(
                padding: EdgeInsets.fromLTRB(
                  Space.sm,
                  Space.xs,
                  Space.sm,
                  Space.xs,
                ),
                background: AppColors.primary,
                radius: Corners.full,
                style: TypeScale.labelMd,
                ink: AppColors.onPrimary,
                children: [TravelText("2. Places")],
              ),
            ),
            TravelIcon("chevron_right", size: 14, color: AppColors.muted),
            TravelButton(
              "k16",
              control: -1,
              group: 1,
              child: TravelPanel(
                padding: EdgeInsets.fromLTRB(
                  Space.sm,
                  Space.xs,
                  Space.sm,
                  Space.xs,
                ),
                radius: Corners.full,
                style: TypeScale.labelMd,
                ink: AppColors.muted,
                children: [TravelText("3. Route")],
              ),
            ),
          ],
        ),
      ],
    ),
    footer: TravelPanel(
      gap: Space.sm,
      stretch: true,
      padding: EdgeInsets.fromLTRB(
        Space.pageMargin,
        Space.md,
        Space.pageMargin,
        Space.md,
      ),
      background: AppColors.surface,
      border: AppColors.border,
      side: "t",
      children: [
        TravelButton(
          "k15",
          control: 1,
          group: 2,
          selected: true,
          child: TravelPanel(
            center: true,
            middle: true,
            stretch: true,
            minHeight: Space.touchTarget,
            background: AppColors.primary,
            radius: Corners.md,
            ink: AppColors.onPrimary,
            children: [
              TravelPanel(
                style: TypeScale.labelLg,
                children: [TravelText("Confirm places & optimize route")],
              ),
            ],
          ),
        ),
      ],
    ),
  );
}
