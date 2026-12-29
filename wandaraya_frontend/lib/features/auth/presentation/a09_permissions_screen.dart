// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class A09PermissionsScreen extends StatelessWidget {
  const A09PermissionsScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "a09",
    body: TravelPanel(
      viewport: true,
      between: true,
      stretch: true,
      padding: EdgeInsets.fromLTRB(
        Space.pageMargin,
        Space.lg,
        Space.pageMargin,
        Space.lg,
      ),
      background: AppColors.background,
      children: [
        TravelPanel(
          gap: Space.xl,
          stretch: true,
          children: [
            TravelPanel(
              horizontal: true,
              center: true,
              between: true,
              stretch: true,
              flex: [0, 1],
              children: [
                TravelImage(
                  "brand/logo.png",
                  width: 32,
                  height: 32,
                  label: "WANDARAYA",
                ),
                TravelButton(
                  "b01",
                  control: 0,
                  group: 0,
                  child: TravelPanel(
                    center: true,
                    middle: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.fromLTRB(Space.sm, 0, Space.sm, 0),
                    style: TypeScale.labelMd,
                    ink: AppColors.muted,
                    children: [TravelText("Skip for now")],
                  ),
                ),
              ],
            ),
            TravelPanel(
              gap: Space.xs,
              stretch: true,
              children: [
                TravelPanel(
                  style: TypeScale.headlineLg,
                  ink: AppColors.primary,
                  heading: true,
                  children: [TravelText("Helpful permissions")],
                ),
                TravelPanel(
                  style: TypeScale.bodyMd,
                  ink: AppColors.muted,
                  children: [
                    TravelText(
                      "Choose each permission separately. You can skip any of these and still plan trips manually.",
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              gap: Space.md,
              stretch: true,
              children: [
                TravelPanel(
                  gap: Space.md,
                  stretch: true,
                  padding: EdgeInsets.all(Space.lg),
                  background: AppColors.surface,
                  border: AppColors.border,
                  radius: Corners.lg,
                  article: true,
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.md,
                      stretch: true,
                      flex: [0, 1],
                      children: [
                        TravelPanel(
                          horizontal: true,
                          center: true,
                          middle: true,
                          width: 44,
                          minHeight: 44,
                          background: AppColors.softAccent,
                          radius: Corners.md,
                          ink: AppColors.primary,
                          flex: [0],
                          children: [TravelIcon("my_location", size: 24)],
                        ),
                        TravelPanel(
                          gap: Space.xs,
                          children: [
                            TravelPanel(
                              style: TypeScale.headlineSm,
                              ink: AppColors.onSurface,
                              heading: true,
                              children: [TravelText("Location access")],
                            ),
                            TravelPanel(
                              style: TypeScale.bodySm,
                              ink: AppColors.muted,
                              children: [
                                TravelText(
                                  "Suggests nearby Sri Lankan sights and sets your starting point for route estimates.",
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
                      stretch: true,
                      flex: [2, 0],
                      children: [
                        TravelButton(
                          "preview",
                          control: 1,
                          group: 1,
                          selected: true,
                          child: TravelPanel(
                            center: true,
                            middle: true,
                            stretch: true,
                            minHeight: Space.touchTarget,
                            padding: EdgeInsets.fromLTRB(
                              Space.lg,
                              Space.sm,
                              Space.lg,
                              Space.sm,
                            ),
                            background: AppColors.primary,
                            radius: Corners.md,
                            style: TypeScale.labelMd,
                            ink: AppColors.onPrimary,
                            children: [TravelText("Allow location")],
                          ),
                        ),
                        TravelButton(
                          "city",
                          control: 2,
                          group: 1,
                          child: TravelPanel(
                            center: true,
                            middle: true,
                            minHeight: Space.touchTarget,
                            padding: EdgeInsets.fromLTRB(
                              Space.lg,
                              Space.sm,
                              Space.lg,
                              Space.sm,
                            ),
                            background: AppColors.surface,
                            border: AppColors.border,
                            radius: Corners.md,
                            style: TypeScale.labelMd,
                            ink: AppColors.secondary,
                            children: [TravelText("Set city manually")],
                          ),
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      center: true,
                      between: true,
                      stretch: true,
                      padding: EdgeInsets.fromLTRB(
                        Space.md,
                        Space.sm,
                        Space.md,
                        Space.sm,
                      ),
                      background: AppColors.surfaceVariant,
                      border: AppColors.border,
                      radius: Corners.md,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [TravelText("Manual fallback city:")],
                        ),
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.primary,
                          children: [TravelText("Colombo, Western")],
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.md,
                  stretch: true,
                  padding: EdgeInsets.all(Space.lg),
                  background: AppColors.surface,
                  border: AppColors.border,
                  radius: Corners.lg,
                  article: true,
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.md,
                      stretch: true,
                      flex: [0, 1],
                      children: [
                        TravelPanel(
                          horizontal: true,
                          center: true,
                          middle: true,
                          width: 44,
                          minHeight: 44,
                          background: AppColors.primary95,
                          radius: Corners.md,
                          ink: AppColors.secondary,
                          flex: [0],
                          children: [
                            TravelIcon("notifications_active", size: 24),
                          ],
                        ),
                        TravelPanel(
                          gap: Space.xs,
                          children: [
                            TravelPanel(
                              style: TypeScale.headlineSm,
                              ink: AppColors.onSurface,
                              heading: true,
                              children: [TravelText("Trip & weather alerts")],
                            ),
                            TravelPanel(
                              style: TypeScale.bodySm,
                              ink: AppColors.muted,
                              children: [
                                TravelText(
                                  "Notifies your group chat when rain, closures, or transport delays affect a planned stop.",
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
                      stretch: true,
                      flex: [2, 0],
                      children: [
                        TravelButton(
                          "preview",
                          control: 3,
                          group: 2,
                          child: TravelPanel(
                            center: true,
                            middle: true,
                            stretch: true,
                            minHeight: Space.touchTarget,
                            padding: EdgeInsets.fromLTRB(
                              Space.lg,
                              Space.sm,
                              Space.lg,
                              Space.sm,
                            ),
                            background: AppColors.secondary,
                            radius: Corners.md,
                            style: TypeScale.labelMd,
                            ink: AppColors.onSecondary,
                            children: [TravelText("Allow alerts")],
                          ),
                        ),
                        TravelButton(
                          "b01",
                          control: 4,
                          group: 2,
                          child: TravelPanel(
                            center: true,
                            middle: true,
                            minHeight: Space.touchTarget,
                            padding: EdgeInsets.fromLTRB(
                              Space.lg,
                              Space.sm,
                              Space.lg,
                              Space.sm,
                            ),
                            background: AppColors.surface,
                            border: AppColors.border,
                            radius: Corners.md,
                            style: TypeScale.labelMd,
                            ink: AppColors.muted,
                            children: [TravelText("Not now")],
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ],
            ),
          ],
        ),
        TravelPanel(
          stretch: true,
          padding: EdgeInsets.fromLTRB(0, Space.xl, 0, 0),
          children: [
            TravelButton(
              "b01",
              control: 5,
              group: 3,
              selected: true,
              child: TravelPanel(
                horizontal: true,
                center: true,
                middle: true,
                stretch: true,
                minHeight: Space.touchTarget,
                padding: EdgeInsets.fromLTRB(
                  Space.xl,
                  Space.md,
                  Space.xl,
                  Space.md,
                ),
                background: AppColors.primary,
                radius: Corners.md,
                ink: AppColors.onPrimary,
                flex: [1],
                children: [
                  TravelPanel(
                    style: TypeScale.labelLg,
                    children: [TravelText("Continue to onboarding")],
                  ),
                ],
              ),
            ),
          ],
        ),
      ],
    ),
  );
}
