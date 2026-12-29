// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class C02ExplorePlacesScreen extends StatelessWidget {
  const C02ExplorePlacesScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "c02",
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
            TravelButton(
              "c09",
              control: -1,
              group: 1,
              child: TravelPanel(
                stretch: true,
                background: AppColors.surface,
                border: AppColors.border,
                radius: Corners.lg,
                shadow: true,
                article: true,
                children: [
                  TravelPanel(
                    stretch: true,
                    children: [
                      TravelImage(
                        "images/kandy.svg",
                        height: 160,
                        label: "Temple of the Sacred Tooth Relic in Kandy",
                      ),
                      TravelButton(
                        "save",
                        control: 5,
                        group: 0,
                        label: "Save Kandy Temple",
                        child: TravelPanel(
                          overlay: Alignment.topRight,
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
                          children: [TravelIcon("bookmark_border", size: 20)],
                        ),
                      ),
                    ],
                  ),
                  TravelPanel(
                    gap: Space.xs,
                    stretch: true,
                    padding: EdgeInsets.all(Space.md),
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
                            style: TypeScale.headlineSm,
                            ink: AppColors.primary,
                            heading: true,
                            children: [
                              TravelText("Temple of the Tooth, Kandy"),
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
                            children: [TravelText("2–3 hrs")],
                          ),
                        ],
                      ),
                      TravelPanel(
                        style: TypeScale.bodySm,
                        ink: AppColors.muted,
                        children: [
                          TravelText("Kandy District · Culture & Heritage"),
                        ],
                      ),
                      TravelPanel(
                        style: TypeScale.bodyMd,
                        ink: AppColors.onSurface,
                        children: [
                          TravelText(
                            "Best visited at 06:30 AM or 06:30 PM puja; morning weather is clear for walking by the lake.",
                          ),
                        ],
                      ),
                    ],
                  ),
                ],
              ),
            ),
            TravelButton(
              "c09",
              control: -1,
              group: 1,
              child: TravelPanel(
                stretch: true,
                background: AppColors.surface,
                border: AppColors.border,
                radius: Corners.lg,
                shadow: true,
                article: true,
                children: [
                  TravelPanel(
                    stretch: true,
                    children: [
                      TravelImage(
                        "images/coast.svg",
                        height: 160,
                        label: "Weligama Bay coast",
                      ),
                      TravelButton(
                        "save",
                        control: 6,
                        group: 2,
                        label: "Save Weligama Bay",
                        child: TravelPanel(
                          overlay: Alignment.topRight,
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
                          children: [
                            TravelIcon("bookmark", size: 20, filled: true),
                          ],
                        ),
                      ),
                    ],
                  ),
                  TravelPanel(
                    gap: Space.xs,
                    stretch: true,
                    padding: EdgeInsets.all(Space.md),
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
                            style: TypeScale.headlineSm,
                            ink: AppColors.primary,
                            heading: true,
                            children: [TravelText("Weligama Bay")],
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
                            children: [TravelText("Half day")],
                          ),
                        ],
                      ),
                      TravelPanel(
                        style: TypeScale.bodySm,
                        ink: AppColors.muted,
                        children: [
                          TravelText("Matara District · Beaches & Coastal"),
                        ],
                      ),
                      TravelPanel(
                        style: TypeScale.bodyMd,
                        ink: AppColors.onSurface,
                        children: [
                          TravelText(
                            "Calm southern swells in January, ideal for beginner surfing and sunset coastal walks.",
                          ),
                        ],
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ],
        ),
      ],
    ),
    header: TravelPanel(
      gap: Space.sm,
      stretch: true,
      padding: EdgeInsets.fromLTRB(
        Space.pageMargin,
        Space.md,
        Space.pageMargin,
        Space.sm,
      ),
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
          flex: [1, 1],
          children: [
            TravelPanel(
              style: TypeScale.headlineMd,
              ink: AppColors.primary,
              heading: true,
              children: [TravelText("Explore")],
            ),
            TravelButton(
              "c08",
              control: 0,
              group: 3,
              selected: true,
              child: TravelPanel(
                horizontal: true,
                gap: Space.xs,
                center: true,
                minHeight: Space.touchTarget,
                padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                background: AppColors.softAccent,
                radius: Corners.full,
                style: TypeScale.labelMd,
                ink: AppColors.onSoftAccent,
                flex: [0, 1],
                children: [
                  TravelIcon("map", size: 18),
                  TravelPanel(
                    style: TypeScale.labelMd,
                    children: [TravelText("Map view")],
                  ),
                ],
              ),
            ),
          ],
        ),
        TravelPanel(
          columns: 3,
          gap: Space.xs,
          stretch: true,
          padding: EdgeInsets.all(Space.xs),
          background: AppColors.background,
          border: AppColors.border,
          radius: Corners.md,
          children: [
            TravelButton(
              "c02",
              control: 1,
              group: 4,
              selected: true,
              child: TravelPanel(
                center: true,
                middle: true,
                minHeight: Space.touchTarget,
                padding: EdgeInsets.fromLTRB(Space.xs, 0, Space.xs, 0),
                background: AppColors.primary,
                radius: Corners.sm,
                style: TypeScale.labelMd,
                ink: AppColors.onPrimary,
                children: [
                  TravelPanel(
                    style: TypeScale.labelMd,
                    children: [TravelText("Places")],
                  ),
                ],
              ),
            ),
            TravelButton(
              "j01",
              control: 2,
              group: 4,
              child: TravelPanel(
                center: true,
                middle: true,
                minHeight: Space.touchTarget,
                padding: EdgeInsets.fromLTRB(Space.xs, 0, Space.xs, 0),
                radius: Corners.sm,
                style: TypeScale.labelMd,
                ink: AppColors.onSurface,
                children: [
                  TravelPanel(
                    style: TypeScale.labelMd,
                    children: [TravelText("Ready-made")],
                  ),
                ],
              ),
            ),
            TravelButton(
              "l01",
              control: 3,
              group: 4,
              child: TravelPanel(
                center: true,
                middle: true,
                minHeight: Space.touchTarget,
                padding: EdgeInsets.fromLTRB(Space.xs, 0, Space.xs, 0),
                radius: Corners.sm,
                style: TypeScale.labelMd,
                ink: AppColors.onSurface,
                children: [
                  TravelPanel(
                    style: TypeScale.labelMd,
                    children: [TravelText("Shared plans")],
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
          stretch: true,
          flex: [2, 0],
          children: [
            TravelPanel(
              horizontal: true,
              center: true,
              stretch: true,
              padding: EdgeInsets.symmetric(horizontal: 12),
              gap: 8,
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.md,
              flex: [0, 2],
              children: [
                TravelIcon("search", size: 18, color: AppColors.muted),
                TravelField(
                  kind: "search",
                  hint: "Search places or districts…",
                  initial: "",
                ),
              ],
            ),
            TravelButton(
              "c07",
              control: 4,
              group: 5,
              label: "Filters",
              child: TravelPanel(
                horizontal: true,
                center: true,
                middle: true,
                width: Space.touchTarget,
                minHeight: Space.touchTarget,
                background: AppColors.surface,
                border: AppColors.border,
                radius: Corners.md,
                ink: AppColors.primary,
                flex: [0],
                children: [TravelIcon("tune", size: 20)],
              ),
            ),
          ],
        ),
      ],
    ),
    footer: TravelTabs("c02"),
  );
}
