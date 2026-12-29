// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class C14SavedDestinationsScreen extends StatelessWidget {
  const C14SavedDestinationsScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "c14",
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
              rail: true,
              gap: Space.sm,
              center: true,
              stretch: true,
              padding: EdgeInsets.fromLTRB(0, 0, 0, Space.xs),
              children: [
                TravelButton(
                  "pick",
                  control: 1,
                  group: 0,
                  selected: true,
                  child: TravelPanel(
                    center: true,
                    middle: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.fromLTRB(Space.lg, 0, Space.lg, 0),
                    background: AppColors.softAccent,
                    border: AppColors.aiAccent,
                    radius: Corners.full,
                    style: TypeScale.labelMd,
                    ink: AppColors.onSoftAccent,
                    children: [
                      TravelPanel(
                        style: TypeScale.labelMd,
                        children: [TravelText("All (4)")],
                      ),
                    ],
                  ),
                ),
                TravelButton(
                  "pick",
                  control: 2,
                  group: 0,
                  child: TravelPanel(
                    center: true,
                    middle: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.fromLTRB(Space.lg, 0, Space.lg, 0),
                    background: AppColors.surface,
                    border: AppColors.border,
                    radius: Corners.full,
                    style: TypeScale.labelMd,
                    ink: AppColors.onSurface,
                    children: [
                      TravelPanel(
                        style: TypeScale.labelMd,
                        children: [TravelText("Hill Country (2)")],
                      ),
                    ],
                  ),
                ),
                TravelButton(
                  "pick",
                  control: 3,
                  group: 0,
                  child: TravelPanel(
                    center: true,
                    middle: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.fromLTRB(Space.lg, 0, Space.lg, 0),
                    background: AppColors.surface,
                    border: AppColors.border,
                    radius: Corners.full,
                    style: TypeScale.labelMd,
                    ink: AppColors.onSurface,
                    children: [
                      TravelPanel(
                        style: TypeScale.labelMd,
                        children: [TravelText("Coast (2)")],
                      ),
                    ],
                  ),
                ),
              ],
            ),
            TravelPanel(
              gap: Space.md,
              stretch: true,
              children: [
                TravelPanel(
                  stretch: true,
                  background: AppColors.surface,
                  border: AppColors.border,
                  radius: Corners.lg,
                  article: true,
                  children: [
                    TravelImage(
                      "images/kandy.svg",
                      height: 144,
                      label:
                          "Temple of the Sacred Tooth Relic beside Kandy Lake",
                    ),
                    TravelPanel(
                      gap: Space.sm,
                      stretch: true,
                      padding: EdgeInsets.all(Space.lg),
                      children: [
                        TravelPanel(
                          horizontal: true,
                          gap: Space.sm,
                          between: true,
                          stretch: true,
                          flex: [1, 0],
                          children: [
                            TravelPanel(
                              children: [
                                TravelPanel(
                                  style: TypeScale.headlineSm,
                                  ink: AppColors.primary,
                                  heading: true,
                                  children: [
                                    TravelText("Temple of the Tooth Relic"),
                                  ],
                                ),
                                TravelPanel(
                                  style: TypeScale.bodySm,
                                  ink: AppColors.muted,
                                  children: [
                                    TravelText("Kandy · Cultural Heritage"),
                                  ],
                                ),
                              ],
                            ),
                            TravelButton(
                              "remove",
                              control: 4,
                              group: 1,
                              label: "Remove from saved",
                              child: TravelPanel(
                                horizontal: true,
                                center: true,
                                middle: true,
                                width: Space.touchTarget,
                                minHeight: Space.touchTarget,
                                radius: Corners.full,
                                ink: AppColors.primary,
                                flex: [0],
                                children: [
                                  TravelIcon(
                                    "bookmark",
                                    size: 22,
                                    filled: true,
                                  ),
                                ],
                              ),
                            ),
                          ],
                        ),
                        TravelPanel(
                          horizontal: true,
                          gap: Space.sm,
                          center: true,
                          between: true,
                          stretch: true,
                          padding: EdgeInsets.fromLTRB(0, Space.xs, 0, 0),
                          flex: [1, 1],
                          children: [
                            TravelPanel(
                              style: TypeScale.labelMd,
                              ink: AppColors.aiAccentText,
                              children: [TravelText("Best: Morning Puja")],
                            ),
                            TravelButton(
                              "k02",
                              control: 5,
                              group: 2,
                              selected: true,
                              child: TravelPanel(
                                center: true,
                                middle: true,
                                minHeight: Space.touchTarget,
                                padding: EdgeInsets.fromLTRB(
                                  Space.lg,
                                  0,
                                  Space.lg,
                                  0,
                                ),
                                background: AppColors.softAccent,
                                radius: Corners.md,
                                style: TypeScale.labelMd,
                                ink: AppColors.onSoftAccent,
                                children: [
                                  TravelPanel(
                                    style: TypeScale.labelMd,
                                    children: [TravelText("Add to trip")],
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
                TravelPanel(
                  stretch: true,
                  background: AppColors.surface,
                  border: AppColors.border,
                  radius: Corners.lg,
                  article: true,
                  children: [
                    TravelImage(
                      "images/fort.svg",
                      height: 144,
                      label: "Galle Fort lighthouse and coastal ramparts",
                    ),
                    TravelPanel(
                      gap: Space.sm,
                      stretch: true,
                      padding: EdgeInsets.all(Space.lg),
                      children: [
                        TravelPanel(
                          horizontal: true,
                          gap: Space.sm,
                          between: true,
                          stretch: true,
                          flex: [1, 0],
                          children: [
                            TravelPanel(
                              children: [
                                TravelPanel(
                                  style: TypeScale.headlineSm,
                                  ink: AppColors.primary,
                                  heading: true,
                                  children: [TravelText("Galle Dutch Fort")],
                                ),
                                TravelPanel(
                                  style: TypeScale.bodySm,
                                  ink: AppColors.muted,
                                  children: [
                                    TravelText("Galle · UNESCO Heritage"),
                                  ],
                                ),
                              ],
                            ),
                            TravelButton(
                              "remove",
                              control: 6,
                              group: 3,
                              label: "Remove from saved",
                              child: TravelPanel(
                                horizontal: true,
                                center: true,
                                middle: true,
                                width: Space.touchTarget,
                                minHeight: Space.touchTarget,
                                radius: Corners.full,
                                ink: AppColors.primary,
                                flex: [0],
                                children: [
                                  TravelIcon(
                                    "bookmark",
                                    size: 22,
                                    filled: true,
                                  ),
                                ],
                              ),
                            ),
                          ],
                        ),
                        TravelPanel(
                          horizontal: true,
                          gap: Space.sm,
                          center: true,
                          between: true,
                          stretch: true,
                          padding: EdgeInsets.fromLTRB(0, Space.xs, 0, 0),
                          flex: [1, 1],
                          children: [
                            TravelPanel(
                              style: TypeScale.labelMd,
                              ink: AppColors.aiAccentText,
                              children: [TravelText("Best: 16:30 Sunset Walk")],
                            ),
                            TravelButton(
                              "k02",
                              control: 7,
                              group: 4,
                              selected: true,
                              child: TravelPanel(
                                center: true,
                                middle: true,
                                minHeight: Space.touchTarget,
                                padding: EdgeInsets.fromLTRB(
                                  Space.lg,
                                  0,
                                  Space.lg,
                                  0,
                                ),
                                background: AppColors.softAccent,
                                radius: Corners.md,
                                style: TypeScale.labelMd,
                                ink: AppColors.onSoftAccent,
                                children: [
                                  TravelPanel(
                                    style: TypeScale.labelMd,
                                    children: [TravelText("Add to trip")],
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
              ],
            ),
            TravelPanel(
              horizontal: true,
              gap: Space.sm,
              center: true,
              between: true,
              stretch: true,
              padding: EdgeInsets.fromLTRB(
                Space.lg,
                Space.sm,
                Space.lg,
                Space.sm,
              ),
              background: AppColors.surfaceVariant,
              border: AppColors.border,
              radius: Corners.md,
              flex: [1, 1],
              children: [
                TravelPanel(
                  style: TypeScale.bodySm,
                  ink: AppColors.onSurfaceVariant,
                  children: [TravelText("Removed Nine Arch Bridge")],
                ),
                TravelButton(
                  "undo",
                  control: 8,
                  group: 5,
                  child: TravelPanel(
                    center: true,
                    middle: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.fromLTRB(Space.sm, 0, Space.sm, 0),
                    style: TypeScale.labelMd,
                    ink: AppColors.secondary,
                    children: [
                      TravelPanel(
                        style: TypeScale.labelMd,
                        children: [TravelText("Undo")],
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
      between: true,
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
      flex: [1],
      children: [
        TravelPanel(
          horizontal: true,
          gap: Space.sm,
          center: true,
          flex: [0, 1],
          children: [
            TravelButton(
              "back",
              control: 0,
              group: 6,
              label: "Back to Explore",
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
                  children: [TravelText("Saved Destinations")],
                ),
                TravelPanel(
                  style: TypeScale.bodySm,
                  ink: AppColors.muted,
                  children: [TravelText("4 places bookmarked")],
                ),
              ],
            ),
          ],
        ),
      ],
    ),
  );
}
