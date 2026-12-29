// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class B08MoodVibeScreen extends StatelessWidget {
  const B08MoodVibeScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "b08",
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
              gap: Space.md,
              center: true,
              between: true,
              stretch: true,
              flex: [0, 2, 0],
              children: [
                TravelButton(
                  "back",
                  control: 0,
                  group: 0,
                  label: "Go back",
                  child: TravelPanel(
                    horizontal: true,
                    center: true,
                    middle: true,
                    width: Space.touchTarget,
                    minHeight: Space.touchTarget,
                    background: AppColors.surface,
                    border: AppColors.border,
                    radius: Corners.full,
                    ink: AppColors.onSurface,
                    flex: [0],
                    children: [TravelIcon("arrow_back", size: 22)],
                  ),
                ),
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  children: [
                    TravelPanel(
                      horizontal: true,
                      center: true,
                      between: true,
                      stretch: true,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.primary,
                          children: [TravelText("Step 8 of 11")],
                        ),
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.muted,
                          children: [TravelText("Vibe")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      stretch: true,
                      minHeight: 6,
                      background: AppColors.border,
                      radius: Corners.full,
                      children: [
                        TravelPanel(
                          fraction: 0.72,
                          minHeight: 6,
                          background: AppColors.aiAccent,
                          radius: Corners.full,
                          children: [],
                        ),
                      ],
                    ),
                  ],
                ),
                TravelButton(
                  "c01",
                  control: 1,
                  group: 0,
                  child: TravelPanel(
                    center: true,
                    middle: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.fromLTRB(Space.sm, 0, Space.sm, 0),
                    style: TypeScale.labelMd,
                    ink: AppColors.muted,
                    children: [TravelText("Skip")],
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
                  children: [TravelText("What’s the vibe for this trip?")],
                ),
                TravelPanel(
                  style: TypeScale.bodyMd,
                  ink: AppColors.muted,
                  children: [
                    TravelText(
                      "Pick the atmosphere you want most, or skip and let the group conversation guide it.",
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              gap: Space.md,
              stretch: true,
              children: [
                TravelButton(
                  "pick",
                  control: 2,
                  group: 1,
                  selected: true,
                  child: TravelPanel(
                    horizontal: true,
                    gap: Space.md,
                    center: true,
                    between: true,
                    padding: EdgeInsets.all(Space.lg),
                    background: AppColors.softAccent,
                    border: AppColors.aiAccent,
                    radius: Corners.lg,
                    flex: [1, 0],
                    children: [
                      TravelPanel(
                        horizontal: true,
                        gap: Space.md,
                        center: true,
                        flex: [0, 1],
                        children: [
                          TravelIcon(
                            "self_improvement",
                            size: 24,
                            color: AppColors.aiAccentText,
                          ),
                          TravelPanel(
                            children: [
                              TravelPanel(
                                style: TypeScale.headlineSm,
                                ink: AppColors.primary,
                                heading: true,
                                children: [TravelText("Relaxing & Unhurried")],
                              ),
                              TravelPanel(
                                style: TypeScale.bodySm,
                                ink: AppColors.onSoftAccent,
                                children: [
                                  TravelText(
                                    "Slow mornings, tea views, sunset beaches",
                                  ),
                                ],
                              ),
                            ],
                          ),
                        ],
                      ),
                      TravelIcon(
                        "check_circle",
                        size: 22,
                        color: AppColors.aiAccentText,
                        filled: true,
                      ),
                    ],
                  ),
                ),
                TravelButton(
                  "pick",
                  control: 3,
                  group: 1,
                  selected: true,
                  child: TravelPanel(
                    horizontal: true,
                    gap: Space.md,
                    center: true,
                    between: true,
                    padding: EdgeInsets.all(Space.lg),
                    background: AppColors.softAccent,
                    border: AppColors.aiAccent,
                    radius: Corners.lg,
                    flex: [1, 0],
                    children: [
                      TravelPanel(
                        horizontal: true,
                        gap: Space.md,
                        center: true,
                        flex: [0, 1],
                        children: [
                          TravelIcon(
                            "photo_camera",
                            size: 24,
                            color: AppColors.aiAccentText,
                          ),
                          TravelPanel(
                            children: [
                              TravelPanel(
                                style: TypeScale.headlineSm,
                                ink: AppColors.primary,
                                heading: true,
                                children: [TravelText("Scenic & Sightseeing")],
                              ),
                              TravelPanel(
                                style: TypeScale.bodySm,
                                ink: AppColors.onSoftAccent,
                                children: [
                                  TravelText(
                                    "Hill country train rides, viewpoints, coastal forts",
                                  ),
                                ],
                              ),
                            ],
                          ),
                        ],
                      ),
                      TravelIcon(
                        "check_circle",
                        size: 22,
                        color: AppColors.aiAccentText,
                        filled: true,
                      ),
                    ],
                  ),
                ),
                TravelButton(
                  "pick",
                  control: 4,
                  group: 1,
                  child: TravelPanel(
                    horizontal: true,
                    gap: Space.md,
                    center: true,
                    between: true,
                    padding: EdgeInsets.all(Space.lg),
                    background: AppColors.surface,
                    border: AppColors.border,
                    radius: Corners.lg,
                    flex: [1, 0],
                    children: [
                      TravelPanel(
                        horizontal: true,
                        gap: Space.md,
                        center: true,
                        flex: [0, 1],
                        children: [
                          TravelIcon(
                            "explore",
                            size: 24,
                            color: AppColors.secondary,
                          ),
                          TravelPanel(
                            children: [
                              TravelPanel(
                                style: TypeScale.headlineSm,
                                ink: AppColors.onSurface,
                                heading: true,
                                children: [TravelText("Adventurous")],
                              ),
                              TravelPanel(
                                style: TypeScale.bodySm,
                                ink: AppColors.muted,
                                children: [
                                  TravelText(
                                    "Hikes, rafting, safaris, water sports",
                                  ),
                                ],
                              ),
                            ],
                          ),
                        ],
                      ),
                      TravelIcon(
                        "radio_button_unchecked",
                        size: 22,
                        color: AppColors.border,
                      ),
                    ],
                  ),
                ),
                TravelButton(
                  "pick",
                  control: 5,
                  group: 1,
                  child: TravelPanel(
                    horizontal: true,
                    gap: Space.md,
                    center: true,
                    between: true,
                    padding: EdgeInsets.all(Space.lg),
                    background: AppColors.surface,
                    border: AppColors.border,
                    radius: Corners.lg,
                    flex: [1, 0],
                    children: [
                      TravelPanel(
                        horizontal: true,
                        gap: Space.md,
                        center: true,
                        flex: [0, 1],
                        children: [
                          TravelIcon(
                            "museum",
                            size: 24,
                            color: AppColors.secondary,
                          ),
                          TravelPanel(
                            children: [
                              TravelPanel(
                                style: TypeScale.headlineSm,
                                ink: AppColors.onSurface,
                                heading: true,
                                children: [TravelText("Cultural & Spiritual")],
                              ),
                              TravelPanel(
                                style: TypeScale.bodySm,
                                ink: AppColors.muted,
                                children: [
                                  TravelText(
                                    "Ancient cities, temples, local traditions",
                                  ),
                                ],
                              ),
                            ],
                          ),
                        ],
                      ),
                      TravelIcon(
                        "radio_button_unchecked",
                        size: 22,
                        color: AppColors.border,
                      ),
                    ],
                  ),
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
              "b09",
              control: 6,
              group: 2,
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
                    children: [TravelText("Review my profile")],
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
