// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class H07TravelPreferencesScreen extends StatelessWidget {
  const H07TravelPreferencesScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "h07",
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
              gap: Space.sm,
              stretch: true,
              padding: EdgeInsets.all(Space.lg),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              children: [
                TravelPanel(
                  style: TypeScale.headlineSm,
                  ink: AppColors.primary,
                  heading: true,
                  children: [TravelText("Interests")],
                ),
                TravelPanel(
                  wrap: true,
                  gap: Space.xs,
                  stretch: true,
                  children: [
                    TravelButton(
                      "toggle",
                      control: 1,
                      group: 0,
                      selected: true,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                        background: AppColors.softAccent,
                        border: AppColors.aiAccent,
                        radius: Corners.full,
                        style: TypeScale.labelMd,
                        ink: AppColors.onSoftAccent,
                        children: [
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Hill Country")],
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "toggle",
                      control: 2,
                      group: 0,
                      selected: true,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                        background: AppColors.softAccent,
                        border: AppColors.aiAccent,
                        radius: Corners.full,
                        style: TypeScale.labelMd,
                        ink: AppColors.onSoftAccent,
                        children: [
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Culture & Tea")],
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "toggle",
                      control: 3,
                      group: 0,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                        background: AppColors.surface,
                        border: AppColors.border,
                        radius: Corners.full,
                        style: TypeScale.labelMd,
                        ink: AppColors.onSurface,
                        children: [
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Wildlife")],
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              gap: Space.sm,
              stretch: true,
              padding: EdgeInsets.all(Space.lg),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              children: [
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  center: true,
                  between: true,
                  stretch: true,
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.muted,
                      children: [TravelText("Default budget")],
                    ),
                    TravelPanel(
                      style: TypeScale.labelLg,
                      ink: AppColors.primary,
                      children: [TravelText("LKR 120,000 / trip")],
                    ),
                  ],
                ),
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  center: true,
                  between: true,
                  stretch: true,
                  padding: EdgeInsets.fromLTRB(0, Space.sm, 0, 0),
                  border: AppColors.border,
                  side: "t",
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.muted,
                      children: [TravelText("Pace")],
                    ),
                    TravelPanel(
                      style: TypeScale.labelLg,
                      ink: AppColors.primary,
                      children: [TravelText("Balanced")],
                    ),
                  ],
                ),
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  center: true,
                  between: true,
                  stretch: true,
                  padding: EdgeInsets.fromLTRB(0, Space.sm, 0, 0),
                  border: AppColors.border,
                  side: "t",
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.muted,
                      children: [TravelText("Transport")],
                    ),
                    TravelPanel(
                      style: TypeScale.labelLg,
                      ink: AppColors.primary,
                      children: [TravelText("Scenic Train & Car")],
                    ),
                  ],
                ),
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  center: true,
                  between: true,
                  stretch: true,
                  padding: EdgeInsets.fromLTRB(0, Space.sm, 0, 0),
                  border: AppColors.border,
                  side: "t",
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.muted,
                      children: [TravelText("Accessibility")],
                    ),
                    TravelPanel(
                      style: TypeScale.labelLg,
                      ink: AppColors.primary,
                      children: [TravelText("Minimal steep climbs")],
                    ),
                  ],
                ),
              ],
            ),
            TravelButton(
              "reset",
              control: 4,
              group: 1,
              child: TravelPanel(
                center: true,
                middle: true,
                stretch: true,
                minHeight: Space.touchTarget,
                padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                background: AppColors.surface,
                border: Color(0x4dE85D5D),
                radius: Corners.md,
                style: TypeScale.labelMd,
                ink: AppColors.errorText,
                children: [
                  TravelPanel(
                    style: TypeScale.labelMd,
                    children: [TravelText("Reset personalization")],
                  ),
                ],
              ),
            ),
          ],
        ),
      ],
    ),
    header: TravelPanel(
      horizontal: true,
      gap: Space.sm,
      center: true,
      stretch: true,
      padding: EdgeInsets.fromLTRB(
        Space.pageMargin,
        Space.sm,
        Space.pageMargin,
        Space.sm,
      ),
      background: AppColors.surface,
      border: AppColors.border,
      side: "b",
      flex: [0, 1],
      children: [
        TravelButton(
          "back",
          control: 0,
          group: 2,
          label: "Back to Profile",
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
          style: TypeScale.headlineSm,
          ink: AppColors.primary,
          heading: true,
          children: [TravelText("Travel Preferences")],
        ),
      ],
    ),
    footer: TravelPanel(
      stretch: true,
      padding: EdgeInsets.fromLTRB(
        Space.pageMargin,
        Space.sm,
        Space.pageMargin,
        Space.sm,
      ),
      background: AppColors.surface,
      border: AppColors.border,
      side: "t",
      children: [
        TravelButton(
          "h05",
          control: 5,
          group: 3,
          selected: true,
          child: TravelPanel(
            center: true,
            middle: true,
            stretch: true,
            minHeight: Space.touchTarget,
            padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
            background: AppColors.primary,
            radius: Corners.md,
            style: TypeScale.labelLg,
            ink: AppColors.onPrimary,
            children: [
              TravelPanel(
                style: TypeScale.labelLg,
                children: [TravelText("Save preferences")],
              ),
            ],
          ),
        ),
      ],
    ),
  );
}
