// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class H09NotificationSettingsScreen extends StatelessWidget {
  const H09NotificationSettingsScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "h09",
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
                  horizontal: true,
                  gap: Space.md,
                  center: true,
                  between: true,
                  stretch: true,
                  minHeight: Space.touchTarget,
                  flex: [1, 0],
                  children: [
                    TravelPanel(
                      children: [
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.onSurface,
                          children: [TravelText("Disruption & weather alerts")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [
                            TravelText("Proactive alerts for confirmed trips"),
                          ],
                        ),
                      ],
                    ),
                    TravelField(
                      kind: "checkbox",
                      hint: "",
                      initial: "",
                      checked: true,
                    ),
                  ],
                ),
                TravelPanel(
                  horizontal: true,
                  gap: Space.md,
                  center: true,
                  between: true,
                  stretch: true,
                  minHeight: Space.touchTarget,
                  padding: EdgeInsets.fromLTRB(0, Space.sm, 0, 0),
                  border: AppColors.border,
                  side: "t",
                  flex: [1, 0],
                  children: [
                    TravelPanel(
                      children: [
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.onSurface,
                          children: [TravelText("Trip reminders")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [
                            TravelText("Departure and Poya holiday notices"),
                          ],
                        ),
                      ],
                    ),
                    TravelField(
                      kind: "checkbox",
                      hint: "",
                      initial: "",
                      checked: true,
                    ),
                  ],
                ),
                TravelPanel(
                  horizontal: true,
                  gap: Space.md,
                  center: true,
                  between: true,
                  stretch: true,
                  minHeight: Space.touchTarget,
                  padding: EdgeInsets.fromLTRB(0, Space.sm, 0, 0),
                  border: AppColors.border,
                  side: "t",
                  flex: [1, 0],
                  children: [
                    TravelPanel(
                      children: [
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.onSurface,
                          children: [TravelText("Group chat updates")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [
                            TravelText("Votes, approvals, and new messages"),
                          ],
                        ),
                      ],
                    ),
                    TravelField(
                      kind: "checkbox",
                      hint: "",
                      initial: "",
                      checked: true,
                    ),
                  ],
                ),
                TravelPanel(
                  horizontal: true,
                  gap: Space.md,
                  center: true,
                  between: true,
                  stretch: true,
                  minHeight: Space.touchTarget,
                  padding: EdgeInsets.fromLTRB(0, Space.sm, 0, 0),
                  border: AppColors.border,
                  side: "t",
                  flex: [1, 0],
                  children: [
                    TravelPanel(
                      children: [
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.onSurface,
                          children: [
                            TravelText("Seasonal travel tips (Optional)"),
                          ],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [TravelText("Off by default")],
                        ),
                      ],
                    ),
                    TravelField(kind: "checkbox", hint: "", initial: ""),
                  ],
                ),
              ],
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
          group: 0,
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
          children: [TravelText("Notification Settings")],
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
          control: 1,
          group: 1,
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
                children: [TravelText("Save notification settings")],
              ),
            ],
          ),
        ),
      ],
    ),
  );
}
