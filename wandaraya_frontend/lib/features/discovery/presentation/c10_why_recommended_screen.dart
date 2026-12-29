// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class C10WhyRecommendedScreen extends StatelessWidget {
  const C10WhyRecommendedScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "c10",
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
              style: TypeScale.bodyMd,
              ink: AppColors.onSurface,
              children: [
                TravelText(
                  "WANDARAYA matched this stop to your Hill Country & Coast brief across five live context checks:",
                ),
              ],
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
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      flex: [0, 1],
                      children: [
                        TravelIcon(
                          "wb_sunny",
                          size: 20,
                          color: AppColors.successText,
                        ),
                        TravelPanel(
                          children: [
                            TravelPanel(
                              style: TypeScale.labelLg,
                              ink: AppColors.onSurface,
                              children: [TravelText("Weather")],
                            ),
                            TravelPanel(
                              style: TypeScale.bodySm,
                              ink: AppColors.muted,
                              children: [TravelText("Clear morning, 24°C")],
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
                      background: AppColors.successContainer,
                      radius: Corners.full,
                      style: TypeScale.labelMd,
                      ink: AppColors.successText,
                      children: [TravelText("Favorable")],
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
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      flex: [0, 1],
                      children: [
                        TravelIcon(
                          "schedule",
                          size: 20,
                          color: AppColors.successText,
                        ),
                        TravelPanel(
                          children: [
                            TravelPanel(
                              style: TypeScale.labelLg,
                              ink: AppColors.onSurface,
                              children: [TravelText("Time of day")],
                            ),
                            TravelPanel(
                              style: TypeScale.bodySm,
                              ink: AppColors.muted,
                              children: [
                                TravelText("09:30 AM arrival fits open hours"),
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
                      background: AppColors.successContainer,
                      radius: Corners.full,
                      style: TypeScale.labelMd,
                      ink: AppColors.successText,
                      children: [TravelText("Favorable")],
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
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      flex: [0, 1],
                      children: [
                        TravelIcon(
                          "event",
                          size: 20,
                          color: AppColors.warningText,
                        ),
                        TravelPanel(
                          children: [
                            TravelPanel(
                              style: TypeScale.labelLg,
                              ink: AppColors.onSurface,
                              children: [TravelText("Poya & holidays")],
                            ),
                            TravelPanel(
                              style: TypeScale.bodySm,
                              ink: AppColors.muted,
                              children: [
                                TravelText("Duruthu Poya on 13 Jan (later)"),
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
                      background: AppColors.warningContainer,
                      radius: Corners.full,
                      style: TypeScale.labelMd,
                      ink: AppColors.warningText,
                      children: [TravelText("Neutral")],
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
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      flex: [0, 1],
                      children: [
                        TravelIcon(
                          "calendar_month",
                          size: 20,
                          color: AppColors.successText,
                        ),
                        TravelPanel(
                          children: [
                            TravelPanel(
                              style: TypeScale.labelLg,
                              ink: AppColors.onSurface,
                              children: [TravelText("Seasonality")],
                            ),
                            TravelPanel(
                              style: TypeScale.bodySm,
                              ink: AppColors.muted,
                              children: [
                                TravelText("Peak dry highland window"),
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
                      background: AppColors.successContainer,
                      radius: Corners.full,
                      style: TypeScale.labelMd,
                      ink: AppColors.successText,
                      children: [TravelText("Favorable")],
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
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      flex: [0, 1],
                      children: [
                        TravelIcon(
                          "mood",
                          size: 20,
                          color: AppColors.aiAccentText,
                        ),
                        TravelPanel(
                          children: [
                            TravelPanel(
                              style: TypeScale.labelLg,
                              ink: AppColors.onSurface,
                              children: [TravelText("Group vibe (consented)")],
                            ),
                            TravelPanel(
                              style: TypeScale.bodySm,
                              ink: AppColors.muted,
                              children: [
                                TravelText("Matches cultural & relaxed pace"),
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
                      ink: AppColors.onSoftAccent,
                      children: [TravelText("Favorable")],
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
              padding: EdgeInsets.all(Space.md),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              flex: [1, 1],
              children: [
                TravelPanel(
                  style: TypeScale.labelMd,
                  ink: AppColors.onSurface,
                  children: [TravelText("Was this helpful?")],
                ),
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  center: true,
                  flex: [1, 1],
                  children: [
                    TravelButton(
                      "pick",
                      control: 1,
                      group: 0,
                      label: "Relevant",
                      child: TravelPanel(
                        horizontal: true,
                        gap: Space.xs,
                        center: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                        background: AppColors.background,
                        border: AppColors.border,
                        radius: Corners.md,
                        style: TypeScale.labelMd,
                        ink: AppColors.primary,
                        flex: [0, 1],
                        children: [
                          TravelIcon("thumb_up", size: 18),
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Yes")],
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "pick",
                      control: 2,
                      group: 0,
                      label: "Not relevant",
                      child: TravelPanel(
                        horizontal: true,
                        gap: Space.xs,
                        center: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                        background: AppColors.background,
                        border: AppColors.border,
                        radius: Corners.md,
                        style: TypeScale.labelMd,
                        ink: AppColors.muted,
                        flex: [0, 1],
                        children: [
                          TravelIcon("thumb_down", size: 18),
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("No")],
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
      flex: [1, 1],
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
              group: 1,
              label: "Back",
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
                  children: [TravelText("Why Recommended")],
                ),
                TravelPanel(
                  style: TypeScale.bodySm,
                  ink: AppColors.muted,
                  children: [TravelText("Temple of the Tooth · 10 Jan")],
                ),
              ],
            ),
          ],
        ),
        TravelPanel(
          padding: EdgeInsets.fromLTRB(Space.sm, Space.xs, Space.sm, Space.xs),
          background: AppColors.softAccent,
          radius: Corners.full,
          style: TypeScale.labelMd,
          ink: AppColors.onSoftAccent,
          children: [TravelText("Demo")],
        ),
      ],
    ),
  );
}
