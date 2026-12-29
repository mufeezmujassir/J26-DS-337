// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class H05ProfileScreen extends StatelessWidget {
  const H05ProfileScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "h05",
    body: TravelPanel(
      viewport: true,
      between: true,
      stretch: true,
      background: AppColors.background,
      children: [
        TravelPanel(
          gap: Space.lg,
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
              stretch: true,
              padding: EdgeInsets.all(Space.lg),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              shadow: true,
              flex: [0, 2],
              children: [
                TravelPanel(
                  horizontal: true,
                  center: true,
                  middle: true,
                  width: 56,
                  minHeight: 56,
                  background: AppColors.primary,
                  radius: Corners.full,
                  ink: AppColors.onPrimary,
                  flex: [1],
                  children: [
                    TravelPanel(
                      style: TypeScale.headlineSm,
                      heading: true,
                      children: [TravelText("NP")],
                    ),
                  ],
                ),
                TravelPanel(
                  children: [
                    TravelPanel(
                      style: TypeScale.headlineSm,
                      ink: AppColors.primary,
                      heading: true,
                      children: [TravelText("Nadeesha Perera")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.muted,
                      children: [TravelText("nadeesha@wandaraya.lk")],
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              stretch: true,
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              children: [
                TravelButton(
                  "h07",
                  control: 1,
                  group: 0,
                  child: TravelPanel(
                    horizontal: true,
                    gap: Space.sm,
                    center: true,
                    between: true,
                    stretch: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.fromLTRB(
                      Space.md,
                      Space.sm,
                      Space.md,
                      Space.sm,
                    ),
                    flex: [1, 0],
                    children: [
                      TravelPanel(
                        horizontal: true,
                        gap: Space.sm,
                        center: true,
                        flex: [0, 1],
                        children: [
                          TravelIcon(
                            "tune",
                            size: 20,
                            color: AppColors.secondary,
                          ),
                          TravelPanel(
                            style: TypeScale.labelLg,
                            ink: AppColors.onSurface,
                            children: [TravelText("Travel preferences")],
                          ),
                        ],
                      ),
                      TravelIcon(
                        "chevron_right",
                        size: 20,
                        color: AppColors.muted,
                      ),
                    ],
                  ),
                ),
                TravelButton(
                  "h08",
                  control: 2,
                  group: 0,
                  child: TravelPanel(
                    horizontal: true,
                    gap: Space.sm,
                    center: true,
                    between: true,
                    stretch: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.fromLTRB(
                      Space.md,
                      Space.sm,
                      Space.md,
                      Space.sm,
                    ),
                    flex: [1, 0],
                    children: [
                      TravelPanel(
                        horizontal: true,
                        gap: Space.sm,
                        center: true,
                        flex: [0, 1],
                        children: [
                          TravelIcon(
                            "translate",
                            size: 20,
                            color: AppColors.secondary,
                          ),
                          TravelPanel(
                            style: TypeScale.labelLg,
                            ink: AppColors.onSurface,
                            children: [TravelText("Language & Singlish")],
                          ),
                        ],
                      ),
                      TravelIcon(
                        "chevron_right",
                        size: 20,
                        color: AppColors.muted,
                      ),
                    ],
                  ),
                ),
                TravelButton(
                  "h09",
                  control: 3,
                  group: 0,
                  child: TravelPanel(
                    horizontal: true,
                    gap: Space.sm,
                    center: true,
                    between: true,
                    stretch: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.fromLTRB(
                      Space.md,
                      Space.sm,
                      Space.md,
                      Space.sm,
                    ),
                    flex: [1, 0],
                    children: [
                      TravelPanel(
                        horizontal: true,
                        gap: Space.sm,
                        center: true,
                        flex: [0, 1],
                        children: [
                          TravelIcon(
                            "notifications",
                            size: 20,
                            color: AppColors.secondary,
                          ),
                          TravelPanel(
                            style: TypeScale.labelLg,
                            ink: AppColors.onSurface,
                            children: [TravelText("Notification settings")],
                          ),
                        ],
                      ),
                      TravelIcon(
                        "chevron_right",
                        size: 20,
                        color: AppColors.muted,
                      ),
                    ],
                  ),
                ),
                TravelButton(
                  "h10",
                  control: 4,
                  group: 0,
                  child: TravelPanel(
                    horizontal: true,
                    gap: Space.sm,
                    center: true,
                    between: true,
                    stretch: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.fromLTRB(
                      Space.md,
                      Space.sm,
                      Space.md,
                      Space.sm,
                    ),
                    flex: [1, 0],
                    children: [
                      TravelPanel(
                        horizontal: true,
                        gap: Space.sm,
                        center: true,
                        flex: [0, 1],
                        children: [
                          TravelIcon(
                            "verified_user",
                            size: 20,
                            color: AppColors.secondary,
                          ),
                          TravelPanel(
                            style: TypeScale.labelLg,
                            ink: AppColors.onSurface,
                            children: [TravelText("Privacy & consent")],
                          ),
                        ],
                      ),
                      TravelIcon(
                        "chevron_right",
                        size: 20,
                        color: AppColors.muted,
                      ),
                    ],
                  ),
                ),
                TravelButton(
                  "h11",
                  control: 5,
                  group: 0,
                  child: TravelPanel(
                    horizontal: true,
                    gap: Space.sm,
                    center: true,
                    between: true,
                    stretch: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.fromLTRB(
                      Space.md,
                      Space.sm,
                      Space.md,
                      Space.sm,
                    ),
                    flex: [1, 0],
                    children: [
                      TravelPanel(
                        horizontal: true,
                        gap: Space.sm,
                        center: true,
                        flex: [0, 1],
                        children: [
                          TravelIcon(
                            "security",
                            size: 20,
                            color: AppColors.secondary,
                          ),
                          TravelPanel(
                            style: TypeScale.labelLg,
                            ink: AppColors.onSurface,
                            children: [TravelText("Security & sessions")],
                          ),
                        ],
                      ),
                      TravelIcon(
                        "chevron_right",
                        size: 20,
                        color: AppColors.muted,
                      ),
                    ],
                  ),
                ),
                TravelButton(
                  "h12",
                  control: 6,
                  group: 0,
                  child: TravelPanel(
                    horizontal: true,
                    gap: Space.sm,
                    center: true,
                    between: true,
                    stretch: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.fromLTRB(
                      Space.md,
                      Space.sm,
                      Space.md,
                      Space.sm,
                    ),
                    flex: [1, 0],
                    children: [
                      TravelPanel(
                        horizontal: true,
                        gap: Space.sm,
                        center: true,
                        flex: [0, 1],
                        children: [
                          TravelIcon(
                            "database",
                            size: 20,
                            color: AppColors.secondary,
                          ),
                          TravelPanel(
                            style: TypeScale.labelLg,
                            ink: AppColors.onSurface,
                            children: [TravelText("Data controls")],
                          ),
                        ],
                      ),
                      TravelIcon(
                        "chevron_right",
                        size: 20,
                        color: AppColors.muted,
                      ),
                    ],
                  ),
                ),
              ],
            ),
            TravelButton(
              "logout",
              control: 7,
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
                style: TypeScale.labelLg,
                ink: AppColors.errorText,
                children: [
                  TravelPanel(
                    style: TypeScale.labelLg,
                    children: [TravelText("Sign out")],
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
      between: true,
      stretch: true,
      padding: EdgeInsets.fromLTRB(
        Space.pageMargin,
        Space.md,
        Space.pageMargin,
        Space.md,
      ),
      background: AppColors.surface,
      border: AppColors.border,
      side: "b",
      flex: [1, 1],
      children: [
        TravelPanel(
          style: TypeScale.headlineMd,
          ink: AppColors.primary,
          heading: true,
          children: [TravelText("Profile")],
        ),
        TravelButton(
          "edit",
          control: 0,
          group: 2,
          selected: true,
          child: TravelPanel(
            center: true,
            middle: true,
            minHeight: Space.touchTarget,
            padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
            background: AppColors.softAccent,
            radius: Corners.full,
            style: TypeScale.labelMd,
            ink: AppColors.onSoftAccent,
            children: [
              TravelPanel(
                style: TypeScale.labelMd,
                children: [TravelText("Edit")],
              ),
            ],
          ),
        ),
      ],
    ),
    footer: TravelTabs("h05"),
  );
}
