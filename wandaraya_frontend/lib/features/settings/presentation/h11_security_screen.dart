// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class H11SecurityScreen extends StatelessWidget {
  const H11SecurityScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "h11",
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
              horizontal: true,
              gap: Space.md,
              center: true,
              between: true,
              stretch: true,
              padding: EdgeInsets.all(Space.lg),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              flex: [1, 1],
              children: [
                TravelPanel(
                  children: [
                    TravelPanel(
                      style: TypeScale.headlineSm,
                      ink: AppColors.primary,
                      heading: true,
                      children: [TravelText("Password")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.muted,
                      children: [TravelText("Last updated 30 days ago")],
                    ),
                  ],
                ),
                TravelButton(
                  "a07",
                  control: 1,
                  group: 0,
                  selected: true,
                  child: TravelPanel(
                    center: true,
                    middle: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                    background: AppColors.softAccent,
                    radius: Corners.md,
                    style: TypeScale.labelMd,
                    ink: AppColors.onSoftAccent,
                    children: [
                      TravelPanel(
                        style: TypeScale.labelMd,
                        children: [TravelText("Change")],
                      ),
                    ],
                  ),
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
                  style: TypeScale.headlineSm,
                  ink: AppColors.primary,
                  heading: true,
                  children: [TravelText("Active sessions")],
                ),
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  center: true,
                  between: true,
                  stretch: true,
                  padding: EdgeInsets.fromLTRB(0, Space.xs, 0, Space.xs),
                  border: AppColors.border,
                  side: "b",
                  flex: [1],
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      flex: [0, 1],
                      children: [
                        TravelIcon(
                          "smartphone",
                          size: 20,
                          color: AppColors.primary,
                        ),
                        TravelPanel(
                          children: [
                            TravelPanel(
                              style: TypeScale.labelLg,
                              ink: AppColors.onSurface,
                              children: [TravelText("Pixel 8 · Colombo")],
                            ),
                            TravelPanel(
                              style: TypeScale.bodySm,
                              ink: AppColors.successText,
                              children: [
                                TravelText("This device · Active now"),
                              ],
                            ),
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
                  between: true,
                  stretch: true,
                  padding: EdgeInsets.fromLTRB(0, Space.xs, 0, Space.xs),
                  flex: [1],
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      flex: [0, 1],
                      children: [
                        TravelIcon(
                          "laptop_mac",
                          size: 20,
                          color: AppColors.muted,
                        ),
                        TravelPanel(
                          children: [
                            TravelPanel(
                              style: TypeScale.labelLg,
                              ink: AppColors.onSurface,
                              children: [TravelText("Chrome · Colombo")],
                            ),
                            TravelPanel(
                              style: TypeScale.bodySm,
                              ink: AppColors.muted,
                              children: [TravelText("2 days ago")],
                            ),
                          ],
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
                    children: [TravelText("Sign out other sessions")],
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
          children: [TravelText("Security & Sessions")],
        ),
      ],
    ),
  );
}
