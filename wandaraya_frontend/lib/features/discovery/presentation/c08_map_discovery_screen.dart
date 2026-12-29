// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class C08MapDiscoveryScreen extends StatelessWidget {
  const C08MapDiscoveryScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "c08",
    body: TravelPanel(
      viewport: true,
      between: true,
      stretch: true,
      background: AppColors.background,
      children: [
        TravelPanel(
          between: true,
          stretch: true,
          children: [
            TravelPanel(
              horizontal: true,
              center: true,
              middle: true,
              stretch: true,
              minHeight: 420,
              padding: EdgeInsets.all(Space.lg),
              background: AppColors.secondary95,
              border: AppColors.border,
              side: "b",
              flex: [2, 0],
              children: [
                TravelPanel(
                  gap: Space.lg,
                  center: true,
                  middle: true,
                  stretch: true,
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.xl,
                      center: true,
                      stretch: true,
                      flex: [1],
                      children: [
                        TravelPanel(
                          horizontal: true,
                          gap: Space.xs,
                          center: true,
                          padding: EdgeInsets.fromLTRB(
                            Space.sm,
                            Space.xs,
                            Space.sm,
                            Space.xs,
                          ),
                          background: AppColors.surface,
                          border: AppColors.border,
                          radius: Corners.full,
                          shadow: true,
                          style: TypeScale.labelMd,
                          ink: AppColors.primary,
                          flex: [0, 1],
                          children: [
                            TravelIcon(
                              "location_on",
                              size: 16,
                              color: AppColors.secondary,
                            ),
                            TravelPanel(
                              style: TypeScale.labelMd,
                              children: [TravelText("Kandy (4)")],
                            ),
                          ],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      gap: Space.lg,
                      center: true,
                      stretch: true,
                      flex: [1],
                      children: [
                        TravelPanel(
                          horizontal: true,
                          gap: Space.xs,
                          center: true,
                          padding: EdgeInsets.fromLTRB(
                            Space.md,
                            Space.xs,
                            Space.md,
                            Space.xs,
                          ),
                          background: AppColors.softAccent,
                          border: AppColors.aiAccent,
                          radius: Corners.full,
                          shadow: true,
                          style: TypeScale.labelMd,
                          ink: AppColors.onSoftAccent,
                          flex: [0, 1],
                          children: [
                            TravelIcon(
                              "location_on",
                              size: 16,
                              color: AppColors.aiAccentText,
                              filled: true,
                            ),
                            TravelPanel(
                              style: TypeScale.labelMd,
                              children: [TravelText("Ella · Selected")],
                            ),
                          ],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      gap: Space.xl,
                      center: true,
                      stretch: true,
                      flex: [1],
                      children: [
                        TravelPanel(
                          horizontal: true,
                          gap: Space.xs,
                          center: true,
                          padding: EdgeInsets.fromLTRB(
                            Space.sm,
                            Space.xs,
                            Space.sm,
                            Space.xs,
                          ),
                          background: AppColors.surface,
                          border: AppColors.border,
                          radius: Corners.full,
                          shadow: true,
                          style: TypeScale.labelMd,
                          ink: AppColors.primary,
                          flex: [0, 1],
                          children: [
                            TravelIcon(
                              "location_on",
                              size: 16,
                              color: AppColors.secondary,
                            ),
                            TravelPanel(
                              style: TypeScale.labelMd,
                              children: [TravelText("Galle (6)")],
                            ),
                          ],
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  overlay: Alignment.bottomRight,
                  gap: Space.xs,
                  children: [
                    TravelButton(
                      "preview",
                      control: 2,
                      group: 0,
                      label: "Recenter map",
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
                        children: [TravelIcon("my_location", size: 20)],
                      ),
                    ),
                    TravelButton(
                      "city",
                      control: 3,
                      group: 0,
                      label: "Set manual location",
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
                        children: [TravelIcon("edit_location_alt", size: 20)],
                      ),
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
              children: [
                TravelPanel(
                  horizontal: true,
                  gap: Space.md,
                  center: true,
                  stretch: true,
                  flex: [0, 2],
                  children: [
                    TravelImage(
                      "images/bridge.svg",
                      width: 80,
                      height: 80,
                      label: "Nine Arch Bridge, Ella",
                    ),
                    TravelPanel(
                      gap: Space.xs,
                      stretch: true,
                      children: [
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.aiAccentText,
                          children: [TravelText("Badulla District · Scenic")],
                        ),
                        TravelPanel(
                          style: TypeScale.headlineSm,
                          ink: AppColors.primary,
                          heading: true,
                          children: [TravelText("Nine Arch Bridge, Ella")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [TravelText("1.5 hrs · Best at 08:30 AM")],
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  columns: 2,
                  gap: Space.sm,
                  stretch: true,
                  children: [
                    TravelButton(
                      "c09",
                      control: 4,
                      group: 1,
                      selected: true,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                        background: AppColors.primary,
                        radius: Corners.md,
                        style: TypeScale.labelMd,
                        ink: AppColors.onPrimary,
                        children: [
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("View details")],
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "k02",
                      control: 5,
                      group: 1,
                      selected: true,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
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
              "c02",
              control: 0,
              group: 2,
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
              style: TypeScale.headlineSm,
              ink: AppColors.primary,
              heading: true,
              children: [TravelText("Map Discovery")],
            ),
          ],
        ),
        TravelButton(
          "c02",
          control: 1,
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
              TravelIcon("view_list", size: 18),
              TravelPanel(
                style: TypeScale.labelMd,
                children: [TravelText("List view")],
              ),
            ],
          ),
        ),
      ],
    ),
  );
}
