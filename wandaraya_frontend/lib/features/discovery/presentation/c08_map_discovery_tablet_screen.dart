// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class C08MapDiscoveryTabletScreen extends StatelessWidget {
  const C08MapDiscoveryTabletScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "c08t",
    body: TravelPanel(
      viewport: true,
      stretch: true,
      background: AppColors.background,
      children: [
        TravelPanel(
          columns: 12,
          gap: Space.lg,
          stretch: true,
          padding: EdgeInsets.fromLTRB(Space.xl, Space.lg, Space.xl, Space.lg),
          spans: [6, 6],
          children: [
            TravelPanel(
              gap: Space.md,
              stretch: true,
              children: [
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  center: true,
                  stretch: true,
                  flex: [2, 0],
                  children: [
                    TravelField(
                      kind: "search",
                      hint: "Search places...",
                      initial: "",
                    ),
                    TravelButton(
                      "c07",
                      control: 0,
                      group: 0,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                        background: AppColors.surface,
                        border: AppColors.border,
                        radius: Corners.md,
                        style: TypeScale.labelMd,
                        ink: AppColors.primary,
                        children: [
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Filter")],
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                TravelPanel(
                  horizontal: true,
                  gap: Space.md,
                  center: true,
                  stretch: true,
                  padding: EdgeInsets.all(Space.md),
                  background: AppColors.softAccent,
                  border: AppColors.aiAccent,
                  radius: Corners.lg,
                  flex: [0, 1],
                  article: true,
                  children: [
                    TravelImage(
                      "images/bridge.svg",
                      width: 64,
                      height: 64,
                      label: "Nine Arch Bridge in Ella",
                    ),
                    TravelPanel(
                      gap: Space.xs,
                      children: [
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.onSoftAccent,
                          heading: true,
                          children: [TravelText("Nine Arch Bridge, Ella")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.onSoftAccent,
                          children: [
                            TravelText("Selected · Morning 07:00–09:30"),
                          ],
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  horizontal: true,
                  gap: Space.md,
                  center: true,
                  stretch: true,
                  padding: EdgeInsets.all(Space.md),
                  background: AppColors.surface,
                  border: AppColors.border,
                  radius: Corners.lg,
                  flex: [0, 1],
                  article: true,
                  children: [
                    TravelImage(
                      "images/kandy.svg",
                      width: 64,
                      height: 64,
                      label: "Kandy Temple of the Tooth",
                    ),
                    TravelPanel(
                      gap: Space.xs,
                      children: [
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.primary,
                          heading: true,
                          children: [TravelText("Temple of the Tooth")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [TravelText("Kandy · LKR 2,000")],
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  horizontal: true,
                  gap: Space.md,
                  center: true,
                  stretch: true,
                  padding: EdgeInsets.all(Space.md),
                  background: AppColors.surface,
                  border: AppColors.border,
                  radius: Corners.lg,
                  flex: [0, 1],
                  article: true,
                  children: [
                    TravelImage(
                      "images/coast.svg",
                      width: 64,
                      height: 64,
                      label: "Weligama Bay surf point",
                    ),
                    TravelPanel(
                      gap: Space.xs,
                      children: [
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.primary,
                          heading: true,
                          children: [TravelText("Weligama Surf Point")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [TravelText("Southern Coast · 30°C")],
                        ),
                      ],
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              between: true,
              stretch: true,
              minHeight: 760,
              padding: EdgeInsets.all(Space.lg),
              background: AppColors.secondary95,
              border: AppColors.border,
              radius: Corners.xl,
              children: [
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
                  background: AppColors.surface,
                  border: AppColors.border,
                  radius: Corners.md,
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.primary,
                      children: [TravelText("Kandy → Ella → Weligama")],
                    ),
                    TravelPanel(
                      style: TypeScale.labelSm,
                      ink: AppColors.muted,
                      children: [TravelText("28 places")],
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.lg,
                  center: true,
                  stretch: true,
                  children: [
                    TravelPanel(
                      padding: EdgeInsets.fromLTRB(
                        Space.md,
                        Space.xs,
                        Space.md,
                        Space.xs,
                      ),
                      background: AppColors.surface,
                      border: AppColors.border,
                      radius: Corners.full,
                      style: TypeScale.labelMd,
                      ink: AppColors.primary,
                      children: [TravelText("Kandy")],
                    ),
                    TravelPanel(
                      horizontal: true,
                      gap: Space.xs,
                      center: true,
                      padding: EdgeInsets.fromLTRB(
                        Space.lg,
                        Space.sm,
                        Space.lg,
                        Space.sm,
                      ),
                      background: AppColors.softAccent,
                      border: AppColors.aiAccent,
                      radius: Corners.full,
                      style: TypeScale.labelMd,
                      ink: AppColors.onSoftAccent,
                      flex: [0, 1],
                      children: [
                        TravelIcon("location_on", size: 16),
                        TravelPanel(children: [TravelText("Ella · Selected")]),
                      ],
                    ),
                    TravelPanel(
                      padding: EdgeInsets.fromLTRB(
                        Space.md,
                        Space.xs,
                        Space.md,
                        Space.xs,
                      ),
                      background: AppColors.surface,
                      border: AppColors.border,
                      radius: Corners.full,
                      style: TypeScale.labelMd,
                      ink: AppColors.primary,
                      children: [TravelText("Weligama")],
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.sm,
                  stretch: true,
                  padding: EdgeInsets.all(Space.md),
                  background: AppColors.surface,
                  border: AppColors.border,
                  radius: Corners.lg,
                  children: [
                    TravelPanel(
                      style: TypeScale.labelLg,
                      ink: AppColors.primary,
                      children: [TravelText("Nine Arch Bridge · Demodara")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.muted,
                      children: [
                        TravelText("96% Match · Clear morning forecast"),
                      ],
                    ),
                    TravelButton(
                      "k02",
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
                        style: TypeScale.labelMd,
                        ink: AppColors.onPrimary,
                        children: [
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Add to Trip Chat")],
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
              group: 2,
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
              group: 2,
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
                  TravelIcon("explore", size: 18, filled: true),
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
              group: 2,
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
              group: 2,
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
                  TravelIcon("luggage", size: 18),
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
              group: 2,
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
