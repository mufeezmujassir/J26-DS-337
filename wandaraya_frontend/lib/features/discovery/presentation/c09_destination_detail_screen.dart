// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class C09DestinationDetailScreen extends StatelessWidget {
  const C09DestinationDetailScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "c09",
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
                  "images/kandy.svg",
                  height: 240,
                  label: "Temple of the Sacred Tooth Relic, Kandy",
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
                      "save",
                      control: 1,
                      group: 0,
                      label: "Save place",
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
                            TravelText("Kandy District · Culture & Heritage"),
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
                        TravelText("Temple of the Sacred Tooth Relic"),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  style: TypeScale.bodyMd,
                  ink: AppColors.onSurface,
                  children: [
                    TravelText(
                      "Sri Dalada Maligawa is a revered Buddhist temple complex beside Kandy Lake, featuring historic shrines, museum galleries, and daily drumming ceremonies.",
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
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      between: true,
                      stretch: true,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.muted,
                          children: [TravelText("Opening hours")],
                        ),
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.onSurface,
                          children: [TravelText("05:30 AM – 08:00 PM")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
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
                          children: [TravelText("Estimated entry")],
                        ),
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.onSurface,
                          children: [TravelText("LKR 2,000 / visitor")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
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
                          children: [TravelText("Accessibility")],
                        ),
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.onSurface,
                          children: [TravelText("Step-free courtyard ramps")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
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
                          children: [TravelText("Etiquette")],
                        ),
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.onSurface,
                          children: [TravelText("Cover shoulders & knees")],
                        ),
                      ],
                    ),
                  ],
                ),
                TravelButton(
                  "c10",
                  control: 2,
                  group: 1,
                  selected: true,
                  child: TravelPanel(
                    horizontal: true,
                    gap: Space.sm,
                    center: true,
                    between: true,
                    stretch: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.fromLTRB(
                      Space.md,
                      Space.sm,
                      Space.md,
                      Space.sm,
                    ),
                    background: AppColors.softAccent,
                    border: Color(0x6619A7A0),
                    radius: Corners.lg,
                    flex: [1, 0],
                    children: [
                      TravelPanel(
                        horizontal: true,
                        gap: Space.sm,
                        center: true,
                        flex: [0, 1],
                        children: [
                          TravelIcon(
                            "auto_awesome",
                            size: 20,
                            color: AppColors.aiAccentText,
                          ),
                          TravelPanel(
                            style: TypeScale.labelMd,
                            ink: AppColors.onSoftAccent,
                            children: [
                              TravelText("Why WANDARAYA recommends this"),
                            ],
                          ),
                        ],
                      ),
                      TravelIcon(
                        "chevron_right",
                        size: 18,
                        color: AppColors.onSoftAccent,
                      ),
                    ],
                  ),
                ),
                TravelPanel(
                  style: TypeScale.bodySm,
                  ink: AppColors.muted,
                  children: [
                    TravelText(
                      "Source: Sri Lanka Tourism & Met Dept · Updated Today 09:30 AM",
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
          "k02",
          control: 3,
          group: 2,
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
                children: [TravelText("Add to trip")],
              ),
            ],
          ),
        ),
      ],
    ),
  );
}
