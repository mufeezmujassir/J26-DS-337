// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class K18ConfirmRouteTransportScreen extends StatelessWidget {
  const K18ConfirmRouteTransportScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "k18",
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
                  style: TypeScale.labelLg,
                  ink: AppColors.primary,
                  children: [TravelText("Selected Transport Legs")],
                ),
                TravelPanel(
                  gap: Space.sm,
                  stretch: true,
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      between: true,
                      padding: EdgeInsets.all(Space.sm),
                      background: AppColors.background,
                      border: AppColors.border,
                      radius: Corners.md,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          horizontal: true,
                          gap: Space.sm,
                          center: true,
                          flex: [0, 1],
                          children: [
                            TravelIcon(
                              "directions_car",
                              size: 20,
                              color: AppColors.secondary,
                            ),
                            TravelPanel(
                              children: [
                                TravelPanel(
                                  style: TypeScale.labelMd,
                                  ink: AppColors.onSurface,
                                  children: [TravelText("Colombo → Kandy")],
                                ),
                                TravelPanel(
                                  style: TypeScale.bodySm,
                                  ink: AppColors.muted,
                                  children: [
                                    TravelText(
                                      "Day 1 · Private Van · ~3.5 hrs",
                                    ),
                                  ],
                                ),
                              ],
                            ),
                          ],
                        ),
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.primary,
                          children: [TravelText("LKR 11,500")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      between: true,
                      padding: EdgeInsets.all(Space.sm),
                      background: AppColors.softAccent,
                      border: Color(0x4d19A7A0),
                      radius: Corners.md,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          horizontal: true,
                          gap: Space.sm,
                          center: true,
                          flex: [0, 1],
                          children: [
                            TravelIcon(
                              "train",
                              size: 20,
                              color: AppColors.primary,
                            ),
                            TravelPanel(
                              children: [
                                TravelPanel(
                                  style: TypeScale.labelMd,
                                  ink: AppColors.primary,
                                  children: [
                                    TravelText("Kandy → Ella (Scenic)"),
                                  ],
                                ),
                                TravelPanel(
                                  style: TypeScale.bodySm,
                                  ink: AppColors.onSoftAccent,
                                  children: [
                                    TravelText(
                                      "Day 2 · Rail · ~6 hrs · 3 seats",
                                    ),
                                  ],
                                ),
                              ],
                            ),
                          ],
                        ),
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.primary,
                          children: [TravelText("LKR 4,500")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      between: true,
                      padding: EdgeInsets.all(Space.sm),
                      background: AppColors.background,
                      border: AppColors.border,
                      radius: Corners.md,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          horizontal: true,
                          gap: Space.sm,
                          center: true,
                          flex: [0, 1],
                          children: [
                            TravelIcon(
                              "directions_car",
                              size: 20,
                              color: AppColors.secondary,
                            ),
                            TravelPanel(
                              children: [
                                TravelPanel(
                                  style: TypeScale.labelMd,
                                  ink: AppColors.onSurface,
                                  children: [
                                    TravelText("Ella → Weligama → Galle"),
                                  ],
                                ),
                                TravelPanel(
                                  style: TypeScale.bodySm,
                                  ink: AppColors.muted,
                                  children: [
                                    TravelText("Days 4–5 · Private Van"),
                                  ],
                                ),
                              ],
                            ),
                          ],
                        ),
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.primary,
                          children: [TravelText("LKR 18,000")],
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
    header: TravelPanel(
      stretch: true,
      background: AppColors.surface,
      border: AppColors.border,
      side: "b",
      children: [
        TravelPanel(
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
          flex: [2, 0],
          children: [
            TravelPanel(
              horizontal: true,
              gap: Space.sm,
              center: true,
              flex: [0, 2],
              children: [
                TravelButton(
                  "k01",
                  control: 0,
                  group: 0,
                  label: "Back to Chats",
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
                      children: [TravelText("Confirm Route")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.muted,
                      children: [TravelText("Balanced Train + Van · Demo")],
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
              ink: AppColors.primary,
              children: [TravelText("LKR 34,000")],
            ),
          ],
        ),
      ],
    ),
    footer: TravelPanel(
      gap: Space.sm,
      stretch: true,
      padding: EdgeInsets.fromLTRB(
        Space.pageMargin,
        Space.md,
        Space.pageMargin,
        Space.md,
      ),
      background: AppColors.surface,
      border: AppColors.border,
      side: "t",
      children: [
        TravelButton(
          "k19",
          control: 1,
          group: 1,
          selected: true,
          child: TravelPanel(
            center: true,
            middle: true,
            stretch: true,
            minHeight: Space.touchTarget,
            background: AppColors.primary,
            radius: Corners.md,
            ink: AppColors.onPrimary,
            children: [
              TravelPanel(
                style: TypeScale.labelLg,
                children: [TravelText("Confirm route & choose stays")],
              ),
            ],
          ),
        ),
      ],
    ),
  );
}
