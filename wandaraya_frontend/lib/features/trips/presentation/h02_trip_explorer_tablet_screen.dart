// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class H02TripExplorerTabletScreen extends StatelessWidget {
  const H02TripExplorerTabletScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "h02t",
    body: TravelPanel(
      viewport: true,
      stretch: true,
      background: AppColors.background,
      children: [
        TravelPanel(
          gap: Space.lg,
          stretch: true,
          padding: EdgeInsets.all(Space.xl),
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
              radius: Corners.xl,
              flex: [1, 1],
              children: [
                TravelPanel(
                  gap: Space.xs,
                  children: [
                    TravelPanel(
                      style: TypeScale.labelSm,
                      ink: AppColors.successText,
                      children: [
                        TravelText("Confirmed · Plan v1.1 · 10–14 Jan"),
                      ],
                    ),
                    TravelPanel(
                      style: TypeScale.headlineMd,
                      ink: AppColors.primary,
                      heading: true,
                      children: [TravelText("Hill Country & Coast")],
                    ),
                  ],
                ),
                TravelButton(
                  "k08",
                  control: 0,
                  group: 0,
                  selected: true,
                  child: TravelPanel(
                    center: true,
                    middle: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.fromLTRB(Space.lg, 0, Space.lg, 0),
                    background: AppColors.primary,
                    radius: Corners.md,
                    style: TypeScale.labelMd,
                    ink: AppColors.onPrimary,
                    children: [
                      TravelPanel(
                        style: TypeScale.labelMd,
                        children: [TravelText("Edit in chat")],
                      ),
                    ],
                  ),
                ),
              ],
            ),
            TravelPanel(
              columns: 12,
              gap: Space.lg,
              stretch: true,
              spans: [7, 5],
              children: [
                TravelPanel(
                  gap: Space.sm,
                  stretch: true,
                  children: [
                    TravelPanel(
                      style: TypeScale.headlineSm,
                      ink: AppColors.primary,
                      heading: true,
                      children: [TravelText("Day-by-Day Plan")],
                    ),
                    TravelPanel(
                      gap: Space.xs,
                      stretch: true,
                      padding: EdgeInsets.all(Space.md),
                      background: AppColors.surface,
                      border: AppColors.border,
                      radius: Corners.lg,
                      article: true,
                      children: [
                        TravelPanel(
                          style: TypeScale.labelSm,
                          ink: AppColors.aiAccentText,
                          children: [TravelText("Day 1 · 10 Jan · Kandy")],
                        ),
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.primary,
                          children: [TravelText("Temple of the Tooth & Lake")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      gap: Space.xs,
                      stretch: true,
                      padding: EdgeInsets.all(Space.md),
                      background: AppColors.surface,
                      border: AppColors.border,
                      radius: Corners.lg,
                      article: true,
                      children: [
                        TravelPanel(
                          style: TypeScale.labelSm,
                          ink: AppColors.aiAccentText,
                          children: [TravelText("Days 2–3 · 11–12 Jan · Ella")],
                        ),
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.primary,
                          children: [
                            TravelText("Scenic Train & Nine Arch Bridge"),
                          ],
                        ),
                      ],
                    ),
                    TravelPanel(
                      gap: Space.xs,
                      stretch: true,
                      padding: EdgeInsets.all(Space.md),
                      background: AppColors.surface,
                      border: AppColors.border,
                      radius: Corners.lg,
                      article: true,
                      children: [
                        TravelPanel(
                          style: TypeScale.labelSm,
                          ink: AppColors.aiAccentText,
                          children: [
                            TravelText("Day 4 · 13 Jan · Weligama (Poya)"),
                          ],
                        ),
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.primary,
                          children: [
                            TravelText("Coastal Transfer & Sunset Beach"),
                          ],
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
                          children: [TravelText("Stays & Budget")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.onSurface,
                          children: [
                            TravelText("Night 1: Kandy Hills Veranda"),
                          ],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.onSurface,
                          children: [
                            TravelText("Nights 2–3: Misty Tea Cottage"),
                          ],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.onSurface,
                          children: [TravelText("Night 4: Friend's Villa")],
                        ),
                        TravelPanel(
                          horizontal: true,
                          center: true,
                          between: true,
                          stretch: true,
                          padding: EdgeInsets.fromLTRB(0, Space.sm, 0, 0),
                          border: AppColors.border,
                          side: "t",
                          flex: [1, 1],
                          children: [
                            TravelPanel(
                              style: TypeScale.labelMd,
                              ink: AppColors.muted,
                              children: [TravelText("Est. Total")],
                            ),
                            TravelPanel(
                              style: TypeScale.labelLg,
                              ink: AppColors.primary,
                              children: [TravelText("LKR 114,300")],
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
    header: TravelPanel(
      horizontal: true,
      gap: Space.md,
      center: true,
      between: true,
      stretch: true,
      padding: EdgeInsets.fromLTRB(Space.xl, Space.sm, Space.xl, Space.sm),
      background: AppColors.surface,
      border: AppColors.border,
      side: "b",
      flex: [0, 2],
      children: [
        TravelPanel(
          horizontal: true,
          gap: Space.sm,
          center: true,
          flex: [0, 1],
          children: [
            TravelImage(
              "brand/logo.png",
              width: 32,
              height: 28,
              label: "WANDARAYA logo",
            ),
            TravelPanel(
              style: TypeScale.headlineSm,
              ink: AppColors.primary,
              heading: true,
              children: [TravelText("WANDARAYA")],
            ),
          ],
        ),
        TravelPanel(
          horizontal: true,
          gap: Space.xs,
          center: true,
          flex: [1, 1, 1, 1, 1],
          children: [
            TravelButton(
              "c01",
              control: -1,
              group: 1,
              child: TravelPanel(
                horizontal: true,
                gap: Space.xs,
                center: true,
                minHeight: Space.touchTarget,
                padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                radius: Corners.md,
                style: TypeScale.labelMd,
                ink: AppColors.onSurface,
                flex: [0, 1],
                children: [
                  TravelIcon("home", size: 18),
                  TravelPanel(
                    style: TypeScale.labelMd,
                    children: [TravelText("Home")],
                  ),
                ],
              ),
            ),
            TravelButton(
              "c02",
              control: -1,
              group: 1,
              child: TravelPanel(
                horizontal: true,
                gap: Space.xs,
                center: true,
                minHeight: Space.touchTarget,
                padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                radius: Corners.md,
                style: TypeScale.labelMd,
                ink: AppColors.onSurface,
                flex: [0, 1],
                children: [
                  TravelIcon("explore", size: 18),
                  TravelPanel(
                    style: TypeScale.labelMd,
                    children: [TravelText("Explore")],
                  ),
                ],
              ),
            ),
            TravelButton(
              "k01",
              control: -1,
              group: 1,
              child: TravelPanel(
                horizontal: true,
                gap: Space.xs,
                center: true,
                minHeight: Space.touchTarget,
                padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                radius: Corners.md,
                style: TypeScale.labelMd,
                ink: AppColors.onSurface,
                flex: [0, 1],
                children: [
                  TravelIcon("forum", size: 18),
                  TravelPanel(
                    style: TypeScale.labelMd,
                    children: [TravelText("Chats")],
                  ),
                ],
              ),
            ),
            TravelButton(
              "h01",
              control: -1,
              group: 1,
              selected: true,
              child: TravelPanel(
                horizontal: true,
                gap: Space.xs,
                center: true,
                minHeight: Space.touchTarget,
                padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                background: AppColors.softAccent,
                radius: Corners.md,
                style: TypeScale.labelMd,
                ink: AppColors.onSoftAccent,
                flex: [0, 1],
                children: [
                  TravelIcon("luggage", size: 18, filled: true),
                  TravelPanel(
                    style: TypeScale.labelMd,
                    children: [TravelText("Trips")],
                  ),
                ],
              ),
            ),
            TravelButton(
              "h05",
              control: -1,
              group: 1,
              child: TravelPanel(
                horizontal: true,
                gap: Space.xs,
                center: true,
                minHeight: Space.touchTarget,
                padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                radius: Corners.md,
                style: TypeScale.labelMd,
                ink: AppColors.onSurface,
                flex: [0, 1],
                children: [
                  TravelIcon("person", size: 18),
                  TravelPanel(
                    style: TypeScale.labelMd,
                    children: [TravelText("Profile")],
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
