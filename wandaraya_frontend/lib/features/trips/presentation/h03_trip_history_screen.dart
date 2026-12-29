// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class H03TripHistoryScreen extends StatelessWidget {
  const H03TripHistoryScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "h03",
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
              stretch: true,
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              article: true,
              children: [
                TravelImage(
                  "images/coast.svg",
                  height: 128,
                  label: "Weligama Bay coastline at sunrise",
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
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          children: [
                            TravelPanel(
                              style: TypeScale.headlineSm,
                              ink: AppColors.primary,
                              heading: true,
                              children: [
                                TravelText("Southern Coast Surf & Fort"),
                              ],
                            ),
                            TravelPanel(
                              style: TypeScale.bodySm,
                              ink: AppColors.muted,
                              children: [
                                TravelText("12–15 Dec 2025 · 2 Travelers"),
                              ],
                            ),
                          ],
                        ),
                        TravelPanel(
                          horizontal: true,
                          center: true,
                          padding: EdgeInsets.fromLTRB(
                            Space.sm,
                            Space.xs,
                            Space.sm,
                            Space.xs,
                          ),
                          background: AppColors.successContainer,
                          radius: Corners.full,
                          ink: AppColors.onSuccessContainer,
                          flex: [1],
                          children: [
                            TravelPanel(
                              style: TypeScale.labelSm,
                              children: [TravelText("Completed")],
                            ),
                          ],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      center: true,
                      between: true,
                      stretch: true,
                      ink: AppColors.onSurfaceVariant,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          style: TypeScale.bodySm,
                          children: [TravelText("Weligama · Galle · Mirissa")],
                        ),
                        TravelPanel(
                          style: TypeScale.labelMd,
                          children: [TravelText("LKR 78,400")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      columns: 2,
                      gap: Space.sm,
                      stretch: true,
                      padding: EdgeInsets.fromLTRB(0, Space.xs, 0, 0),
                      border: AppColors.border,
                      side: "t",
                      children: [
                        TravelButton(
                          "h20",
                          control: 1,
                          group: 0,
                          selected: true,
                          child: TravelPanel(
                            center: true,
                            middle: true,
                            minHeight: Space.touchTarget,
                            background: AppColors.softAccent,
                            radius: Corners.md,
                            style: TypeScale.labelMd,
                            ink: AppColors.onSoftAccent,
                            children: [
                              TravelPanel(
                                style: TypeScale.labelMd,
                                children: [TravelText("Duplicate trip")],
                              ),
                            ],
                          ),
                        ),
                        TravelButton(
                          "remove",
                          control: 2,
                          group: 0,
                          child: TravelPanel(
                            center: true,
                            middle: true,
                            minHeight: Space.touchTarget,
                            background: AppColors.surface,
                            border: AppColors.border,
                            radius: Corners.md,
                            style: TypeScale.labelMd,
                            ink: AppColors.errorText,
                            children: [
                              TravelPanel(
                                style: TypeScale.labelMd,
                                children: [TravelText("Delete plan")],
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
              gap: Space.sm,
              stretch: true,
              padding: EdgeInsets.all(Space.lg),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              article: true,
              children: [
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  between: true,
                  stretch: true,
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      children: [
                        TravelPanel(
                          style: TypeScale.headlineSm,
                          ink: AppColors.primary,
                          heading: true,
                          children: [TravelText("Sigiriya & Polonnaruwa Loop")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [TravelText("04–06 Oct 2025 · Solo")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      center: true,
                      padding: EdgeInsets.fromLTRB(
                        Space.sm,
                        Space.xs,
                        Space.sm,
                        Space.xs,
                      ),
                      background: AppColors.surfaceVariant,
                      border: AppColors.border,
                      radius: Corners.full,
                      ink: AppColors.onSurfaceVariant,
                      flex: [1],
                      children: [
                        TravelPanel(
                          style: TypeScale.labelSm,
                          children: [TravelText("Archived")],
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  columns: 2,
                  gap: Space.sm,
                  stretch: true,
                  padding: EdgeInsets.fromLTRB(0, Space.xs, 0, 0),
                  border: AppColors.border,
                  side: "t",
                  children: [
                    TravelButton(
                      "h20",
                      control: 3,
                      group: 1,
                      selected: true,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        minHeight: Space.touchTarget,
                        background: AppColors.softAccent,
                        radius: Corners.md,
                        style: TypeScale.labelMd,
                        ink: AppColors.onSoftAccent,
                        children: [
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Duplicate trip")],
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "h02",
                      control: 4,
                      group: 1,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        minHeight: Space.touchTarget,
                        background: AppColors.surface,
                        border: AppColors.border,
                        radius: Corners.md,
                        style: TypeScale.labelMd,
                        ink: AppColors.primary,
                        children: [
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("View summary")],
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
              group: 2,
              label: "Back to My Trips",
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
                  children: [TravelText("Trip History")],
                ),
                TravelPanel(
                  style: TypeScale.bodySm,
                  ink: AppColors.muted,
                  children: [TravelText("Completed & archived plans")],
                ),
              ],
            ),
          ],
        ),
      ],
    ),
  );
}
