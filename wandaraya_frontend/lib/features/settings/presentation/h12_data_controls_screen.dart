// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class H12DataControlsScreen extends StatelessWidget {
  const H12DataControlsScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "h12",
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
                  gap: Space.sm,
                  stretch: true,
                  flex: [0, 1],
                  children: [
                    TravelIcon(
                      "download",
                      size: 22,
                      color: AppColors.secondary,
                    ),
                    TravelPanel(
                      children: [
                        TravelPanel(
                          style: TypeScale.headlineSm,
                          ink: AppColors.primary,
                          heading: true,
                          children: [TravelText("Export your data")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [
                            TravelText(
                              "Request a copy of your profile, saved places, and trip plans.",
                            ),
                          ],
                        ),
                      ],
                    ),
                  ],
                ),
                TravelButton(
                  "preview",
                  control: 1,
                  group: 0,
                  selected: true,
                  child: TravelPanel(
                    center: true,
                    middle: true,
                    stretch: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                    background: AppColors.softAccent,
                    radius: Corners.md,
                    style: TypeScale.labelMd,
                    ink: AppColors.onSoftAccent,
                    children: [
                      TravelPanel(
                        style: TypeScale.labelMd,
                        children: [TravelText("Request data export")],
                      ),
                    ],
                  ),
                ),
              ],
            ),
            TravelPanel(
              gap: Space.md,
              stretch: true,
              padding: EdgeInsets.all(Space.lg),
              background: AppColors.surface,
              border: Color(0x66E85D5D),
              radius: Corners.lg,
              children: [
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  stretch: true,
                  flex: [0, 1],
                  children: [
                    TravelIcon(
                      "delete_forever",
                      size: 22,
                      color: AppColors.errorText,
                    ),
                    TravelPanel(
                      children: [
                        TravelPanel(
                          style: TypeScale.headlineSm,
                          ink: AppColors.errorText,
                          heading: true,
                          children: [TravelText("Delete account")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [
                            TravelText(
                              "Permanently removes your trips, drafts, and preferences after password reauthentication.",
                            ),
                          ],
                        ),
                      ],
                    ),
                  ],
                ),
                TravelButton(
                  "preview",
                  control: 2,
                  group: 1,
                  child: TravelPanel(
                    center: true,
                    middle: true,
                    stretch: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                    background: AppColors.errorContainer,
                    border: Color(0x4dE85D5D),
                    radius: Corners.md,
                    style: TypeScale.labelMd,
                    ink: AppColors.errorText,
                    children: [
                      TravelPanel(
                        style: TypeScale.labelMd,
                        children: [TravelText("Delete my account")],
                      ),
                    ],
                  ),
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
          children: [TravelText("Data Controls")],
        ),
      ],
    ),
  );
}
