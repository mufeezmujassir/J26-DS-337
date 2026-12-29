// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class J07ReadyMadeTripDetailsScreen extends StatelessWidget {
  const J07ReadyMadeTripDetailsScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "j07",
    body: TravelPanel(
      viewport: true,
      between: true,
      stretch: true,
      background: AppColors.background,
      children: [
        TravelPanel(
          stretch: true,
          children: [
            TravelPanel(
              stretch: true,
              children: [
                TravelImage(
                  "images/bridge.svg",
                  height: 224,
                  label: "Ella Nine Arch Bridge",
                ),
                TravelPanel(
                  overlay: Alignment.topRight,
                  horizontal: true,
                  center: true,
                  between: true,
                  stretch: true,
                  flex: [0, 0],
                  children: [
                    TravelButton(
                      "back",
                      control: 0,
                      group: 0,
                      label: "Back",
                      child: TravelPanel(
                        horizontal: true,
                        center: true,
                        middle: true,
                        width: Space.touchTarget,
                        minHeight: Space.touchTarget,
                        background: AppColors.surface,
                        border: AppColors.border,
                        radius: Corners.full,
                        shadow: true,
                        ink: AppColors.primary,
                        flex: [0],
                        children: [TravelIcon("arrow_back", size: 22)],
                      ),
                    ),
                    TravelButton(
                      "toggle",
                      control: 1,
                      group: 0,
                      label: "Save template",
                      child: TravelPanel(
                        horizontal: true,
                        center: true,
                        middle: true,
                        width: Space.touchTarget,
                        minHeight: Space.touchTarget,
                        background: AppColors.surface,
                        border: AppColors.border,
                        radius: Corners.full,
                        shadow: true,
                        ink: AppColors.primary,
                        flex: [0],
                        children: [TravelIcon("bookmark_border", size: 22)],
                      ),
                    ),
                  ],
                ),
              ],
            ),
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
                  gap: Space.xs,
                  stretch: true,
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
                          ink: AppColors.aiAccentText,
                          children: [
                            TravelText("Editorial Template · Example"),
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
                          ink: AppColors.onSoftAccent,
                          children: [TravelText("Demo")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      style: TypeScale.headlineLg,
                      ink: AppColors.primary,
                      heading: true,
                      children: [
                        TravelText("5-Day Hill Country & Southern Coast"),
                      ],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.muted,
                      children: [
                        TravelText("Colombo → Kandy → Ella → Weligama → Galle"),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  columns: 3,
                  gap: Space.sm,
                  stretch: true,
                  children: [
                    TravelPanel(
                      gap: Space.xs,
                      stretch: true,
                      padding: EdgeInsets.all(Space.sm),
                      background: AppColors.surface,
                      border: AppColors.border,
                      radius: Corners.md,
                      children: [
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.muted,
                          children: [TravelText("Duration")],
                        ),
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.primary,
                          children: [TravelText("5 Days")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      gap: Space.xs,
                      stretch: true,
                      padding: EdgeInsets.all(Space.sm),
                      background: AppColors.surface,
                      border: AppColors.border,
                      radius: Corners.md,
                      children: [
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.muted,
                          children: [TravelText("Stops")],
                        ),
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.primary,
                          children: [TravelText("8 Places")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      gap: Space.xs,
                      stretch: true,
                      padding: EdgeInsets.all(Space.sm),
                      background: AppColors.surface,
                      border: AppColors.border,
                      radius: Corners.md,
                      children: [
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.muted,
                          children: [TravelText("Est. Cost")],
                        ),
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.primary,
                          children: [TravelText("112.5k LKR")],
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.sm,
                  stretch: true,
                  children: [
                    TravelPanel(
                      style: TypeScale.headlineSm,
                      ink: AppColors.primary,
                      heading: true,
                      children: [TravelText("Day-by-day preview")],
                    ),
                    TravelPanel(
                      stretch: true,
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
                          padding: EdgeInsets.all(Space.md),
                          flex: [1, 0],
                          children: [
                            TravelPanel(
                              children: [
                                TravelPanel(
                                  style: TypeScale.labelLg,
                                  ink: AppColors.primary,
                                  children: [
                                    TravelText("Day 1 · Colombo to Kandy"),
                                  ],
                                ),
                                TravelPanel(
                                  style: TypeScale.bodySm,
                                  ink: AppColors.muted,
                                  children: [
                                    TravelText(
                                      "Temple of the Tooth & Kandy Lake",
                                    ),
                                  ],
                                ),
                              ],
                            ),
                            TravelIcon(
                              "expand_more",
                              size: 20,
                              color: AppColors.muted,
                            ),
                          ],
                        ),
                        TravelPanel(
                          horizontal: true,
                          gap: Space.sm,
                          center: true,
                          between: true,
                          stretch: true,
                          padding: EdgeInsets.all(Space.md),
                          flex: [1, 0],
                          children: [
                            TravelPanel(
                              children: [
                                TravelPanel(
                                  style: TypeScale.labelLg,
                                  ink: AppColors.primary,
                                  children: [
                                    TravelText(
                                      "Days 2–3 · Scenic Rail to Ella",
                                    ),
                                  ],
                                ),
                                TravelPanel(
                                  style: TypeScale.bodySm,
                                  ink: AppColors.muted,
                                  children: [
                                    TravelText(
                                      "Nine Arch Bridge & Tea Estate Walk",
                                    ),
                                  ],
                                ),
                              ],
                            ),
                            TravelIcon(
                              "expand_more",
                              size: 20,
                              color: AppColors.muted,
                            ),
                          ],
                        ),
                        TravelPanel(
                          horizontal: true,
                          gap: Space.sm,
                          center: true,
                          between: true,
                          stretch: true,
                          padding: EdgeInsets.all(Space.md),
                          flex: [1, 0],
                          children: [
                            TravelPanel(
                              children: [
                                TravelPanel(
                                  style: TypeScale.labelLg,
                                  ink: AppColors.primary,
                                  children: [
                                    TravelText(
                                      "Days 4–5 · Weligama & Galle Fort",
                                    ),
                                  ],
                                ),
                                TravelPanel(
                                  style: TypeScale.bodySm,
                                  ink: AppColors.muted,
                                  children: [
                                    TravelText(
                                      "Coastal bays, fort ramparts & return",
                                    ),
                                  ],
                                ),
                              ],
                            ),
                            TravelIcon(
                              "expand_more",
                              size: 20,
                              color: AppColors.muted,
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
      ],
    ),
    footer: TravelPanel(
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
      side: "t",
      flex: [2],
      children: [
        TravelButton(
          "k08",
          control: 2,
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
                children: [TravelText("Use this plan in chat")],
              ),
            ],
          ),
        ),
      ],
    ),
  );
}
