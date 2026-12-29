// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class C07FilterSheetScreen extends StatelessWidget {
  const C07FilterSheetScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "c07",
    body: TravelPanel(
      viewport: true,
      between: true,
      stretch: true,
      background: AppColors.background,
      children: [
        TravelPanel(
          gap: Space.xl,
          stretch: true,
          padding: EdgeInsets.fromLTRB(
            Space.pageMargin,
            Space.lg,
            Space.pageMargin,
            Space.lg,
          ),
          children: [
            TravelPanel(
              gap: Space.sm,
              stretch: true,
              children: [
                TravelPanel(
                  style: TypeScale.labelLg,
                  ink: AppColors.primary,
                  heading: true,
                  children: [TravelText("Sri Lanka Region")],
                ),
                TravelPanel(
                  wrap: true,
                  gap: Space.sm,
                  stretch: true,
                  children: [
                    TravelButton(
                      "toggle",
                      control: 2,
                      group: 0,
                      selected: true,
                      child: TravelPanel(
                        horizontal: true,
                        gap: Space.xs,
                        center: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.lg, 0, Space.lg, 0),
                        background: AppColors.softAccent,
                        border: AppColors.aiAccent,
                        radius: Corners.full,
                        style: TypeScale.labelMd,
                        ink: AppColors.onSoftAccent,
                        flex: [0, 1],
                        children: [
                          TravelIcon("check", size: 16),
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Hill Country")],
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "toggle",
                      control: 3,
                      group: 0,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.lg, 0, Space.lg, 0),
                        background: AppColors.surface,
                        border: AppColors.border,
                        radius: Corners.full,
                        style: TypeScale.labelMd,
                        ink: AppColors.onSurface,
                        children: [
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Southern Coast")],
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "toggle",
                      control: 4,
                      group: 0,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.lg, 0, Space.lg, 0),
                        background: AppColors.surface,
                        border: AppColors.border,
                        radius: Corners.full,
                        style: TypeScale.labelMd,
                        ink: AppColors.onSurface,
                        children: [
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Cultural Triangle")],
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "toggle",
                      control: 5,
                      group: 0,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.lg, 0, Space.lg, 0),
                        background: AppColors.surface,
                        border: AppColors.border,
                        radius: Corners.full,
                        style: TypeScale.labelMd,
                        ink: AppColors.onSurface,
                        children: [
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("East Coast")],
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "toggle",
                      control: 6,
                      group: 0,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.lg, 0, Space.lg, 0),
                        background: AppColors.surface,
                        border: AppColors.border,
                        radius: Corners.full,
                        style: TypeScale.labelMd,
                        ink: AppColors.onSurface,
                        children: [
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Colombo & West")],
                          ),
                        ],
                      ),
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
                  style: TypeScale.labelLg,
                  ink: AppColors.primary,
                  heading: true,
                  children: [TravelText("Visit Window")],
                ),
                TravelPanel(
                  columns: 2,
                  gap: Space.sm,
                  stretch: true,
                  children: [
                    TravelPanel(
                      gap: Space.xs,
                      stretch: true,
                      padding: EdgeInsets.all(Space.md),
                      background: AppColors.surface,
                      border: AppColors.border,
                      radius: Corners.md,
                      children: [
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.muted,
                          children: [TravelText("Dates")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodyMd,
                          ink: AppColors.onSurface,
                          children: [TravelText("10–14 Jan 2026")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      gap: Space.xs,
                      stretch: true,
                      padding: EdgeInsets.all(Space.md),
                      background: AppColors.surface,
                      border: AppColors.border,
                      radius: Corners.md,
                      children: [
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.muted,
                          children: [TravelText("Time of day")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodyMd,
                          ink: AppColors.onSurface,
                          children: [TravelText("Morning & Sunset")],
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
              children: [
                TravelPanel(
                  horizontal: true,
                  center: true,
                  between: true,
                  stretch: true,
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      style: TypeScale.labelLg,
                      ink: AppColors.primary,
                      heading: true,
                      children: [TravelText("Entry & Activity Budget")],
                    ),
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.aiAccentText,
                      children: [TravelText("Up to LKR 12,000")],
                    ),
                  ],
                ),
                TravelPanel(
                  wrap: true,
                  gap: Space.sm,
                  stretch: true,
                  children: [
                    TravelButton(
                      "toggle",
                      control: 7,
                      group: 1,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.lg, 0, Space.lg, 0),
                        background: AppColors.surface,
                        border: AppColors.border,
                        radius: Corners.full,
                        style: TypeScale.labelMd,
                        ink: AppColors.onSurface,
                        children: [
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Free")],
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "toggle",
                      control: 8,
                      group: 1,
                      selected: true,
                      child: TravelPanel(
                        horizontal: true,
                        gap: Space.xs,
                        center: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.lg, 0, Space.lg, 0),
                        background: AppColors.softAccent,
                        border: AppColors.aiAccent,
                        radius: Corners.full,
                        style: TypeScale.labelMd,
                        ink: AppColors.onSoftAccent,
                        flex: [0, 1],
                        children: [
                          TravelIcon("check", size: 16),
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Mid-range (LKR)")],
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "toggle",
                      control: 9,
                      group: 1,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.lg, 0, Space.lg, 0),
                        background: AppColors.surface,
                        border: AppColors.border,
                        radius: Corners.full,
                        style: TypeScale.labelMd,
                        ink: AppColors.onSurface,
                        children: [
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Curated Luxury")],
                          ),
                        ],
                      ),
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
                  style: TypeScale.labelLg,
                  ink: AppColors.primary,
                  heading: true,
                  children: [TravelText("Setting & Weather Fit")],
                ),
                TravelPanel(
                  stretch: true,
                  background: AppColors.surface,
                  border: AppColors.border,
                  radius: Corners.lg,
                  children: [
                    TravelPanel(
                      horizontal: true,
                      center: true,
                      between: true,
                      stretch: true,
                      minHeight: Space.touchTarget,
                      padding: EdgeInsets.fromLTRB(
                        Space.lg,
                        Space.md,
                        Space.lg,
                        Space.md,
                      ),
                      flex: [1, 0],
                      children: [
                        TravelPanel(
                          horizontal: true,
                          gap: Space.md,
                          center: true,
                          flex: [0, 1],
                          children: [
                            TravelIcon(
                              "partly_cloudy_day",
                              size: 20,
                              color: AppColors.secondary,
                            ),
                            TravelPanel(
                              style: TypeScale.bodyMd,
                              ink: AppColors.onSurface,
                              children: [
                                TravelText("Weather-suitable for Jan"),
                              ],
                            ),
                          ],
                        ),
                        TravelField(
                          kind: "checkbox",
                          hint: "",
                          initial: "",
                          checked: true,
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      center: true,
                      between: true,
                      stretch: true,
                      minHeight: Space.touchTarget,
                      padding: EdgeInsets.fromLTRB(
                        Space.lg,
                        Space.md,
                        Space.lg,
                        Space.md,
                      ),
                      flex: [1, 0],
                      children: [
                        TravelPanel(
                          horizontal: true,
                          gap: Space.md,
                          center: true,
                          flex: [0, 1],
                          children: [
                            TravelIcon(
                              "roofing",
                              size: 20,
                              color: AppColors.secondary,
                            ),
                            TravelPanel(
                              style: TypeScale.bodyMd,
                              ink: AppColors.onSurface,
                              children: [
                                TravelText("Rain-safe / indoor backup"),
                              ],
                            ),
                          ],
                        ),
                        TravelField(kind: "checkbox", hint: "", initial: ""),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      center: true,
                      between: true,
                      stretch: true,
                      minHeight: Space.touchTarget,
                      padding: EdgeInsets.fromLTRB(
                        Space.lg,
                        Space.md,
                        Space.lg,
                        Space.md,
                      ),
                      flex: [1, 0],
                      children: [
                        TravelPanel(
                          horizontal: true,
                          gap: Space.md,
                          center: true,
                          flex: [0, 1],
                          children: [
                            TravelIcon(
                              "accessible",
                              size: 20,
                              color: AppColors.secondary,
                            ),
                            TravelPanel(
                              style: TypeScale.bodyMd,
                              ink: AppColors.onSurface,
                              children: [TravelText("Step-free & easy access")],
                            ),
                          ],
                        ),
                        TravelField(kind: "checkbox", hint: "", initial: ""),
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
              group: 2,
              label: "Close filters",
              child: TravelPanel(
                horizontal: true,
                center: true,
                middle: true,
                width: Space.touchTarget,
                minHeight: Space.touchTarget,
                radius: Corners.full,
                ink: AppColors.onSurface,
                flex: [0],
                children: [TravelIcon("close", size: 22)],
              ),
            ),
            TravelPanel(
              style: TypeScale.headlineSm,
              ink: AppColors.primary,
              heading: true,
              children: [TravelText("Filter Places")],
            ),
          ],
        ),
        TravelButton(
          "reset",
          control: 1,
          group: 3,
          child: TravelPanel(
            center: true,
            middle: true,
            minHeight: Space.touchTarget,
            padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
            radius: Corners.md,
            style: TypeScale.labelLg,
            ink: AppColors.secondary,
            children: [
              TravelPanel(
                style: TypeScale.labelLg,
                children: [TravelText("Reset all")],
              ),
            ],
          ),
        ),
      ],
    ),
    footer: TravelPanel(
      columns: 2,
      gap: Space.sm,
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
      children: [
        TravelButton(
          "reset",
          control: 10,
          group: 4,
          child: TravelPanel(
            center: true,
            middle: true,
            minHeight: Space.touchTarget,
            padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
            background: AppColors.surface,
            border: AppColors.border,
            radius: Corners.md,
            style: TypeScale.labelLg,
            ink: AppColors.primary,
            children: [
              TravelPanel(
                style: TypeScale.labelLg,
                children: [TravelText("Clear (3)")],
              ),
            ],
          ),
        ),
        TravelButton(
          "c02",
          control: 11,
          group: 4,
          selected: true,
          child: TravelPanel(
            center: true,
            middle: true,
            minHeight: Space.touchTarget,
            padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
            background: AppColors.primary,
            radius: Corners.md,
            style: TypeScale.labelLg,
            ink: AppColors.onPrimary,
            children: [
              TravelPanel(
                style: TypeScale.labelLg,
                children: [TravelText("Show 28 places")],
              ),
            ],
          ),
        ),
      ],
    ),
  );
}
