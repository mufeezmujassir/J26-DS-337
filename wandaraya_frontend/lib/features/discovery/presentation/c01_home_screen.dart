// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class C01HomeScreen extends StatelessWidget {
  const C01HomeScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "c01",
    body: TravelPanel(
      viewport: true,
      between: true,
      stretch: true,
      background: AppColors.background,
      children: [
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
                TravelIcon("search", size: 20, color: AppColors.muted),
                TravelField(
                  kind: "search",
                  hint: "Search Ella, beaches, or ask in Sinhala…",
                  initial: "",
                ),
              ],
            ),
            TravelPanel(
              gap: Space.md,
              stretch: true,
              padding: EdgeInsets.all(Space.lg),
              background: AppColors.primary,
              radius: Corners.lg,
              shadow: true,
              ink: AppColors.onPrimary,
              children: [
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  between: true,
                  stretch: true,
                  flex: [1, 0],
                  children: [
                    TravelPanel(
                      gap: Space.xs,
                      children: [
                        TravelPanel(
                          style: TypeScale.headlineMd,
                          ink: AppColors.onPrimary,
                          heading: true,
                          children: [
                            TravelText("Plan your next Sri Lanka trip in chat"),
                          ],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.primaryContainer,
                          children: [
                            TravelText(
                              "Ask WANDARAYA in English, Sinhala, or Singlish—solo or with your group.",
                            ),
                          ],
                        ),
                      ],
                    ),
                    TravelIcon(
                      "auto_awesome",
                      size: 28,
                      color: AppColors.aiAccent,
                    ),
                  ],
                ),
                TravelButton(
                  "k02",
                  control: 2,
                  group: 0,
                  selected: true,
                  child: TravelPanel(
                    horizontal: true,
                    gap: Space.xs,
                    center: true,
                    middle: true,
                    stretch: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                    background: AppColors.aiAccent,
                    radius: Corners.md,
                    style: TypeScale.labelLg,
                    ink: AppColors.onAiAccent,
                    flex: [0, 1],
                    children: [
                      TravelIcon("forum", size: 20),
                      TravelPanel(
                        style: TypeScale.labelLg,
                        children: [TravelText("Start AI trip chat")],
                      ),
                    ],
                  ),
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
                      style: TypeScale.headlineSm,
                      ink: AppColors.primary,
                      heading: true,
                      children: [TravelText("Continue planning")],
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
                      children: [TravelText("v1.1 Active")],
                    ),
                  ],
                ),
                TravelButton(
                  "h02",
                  control: -1,
                  group: 2,
                  child: TravelPanel(
                    horizontal: true,
                    gap: Space.md,
                    center: true,
                    between: true,
                    stretch: true,
                    padding: EdgeInsets.all(Space.md),
                    background: AppColors.surface,
                    border: AppColors.border,
                    radius: Corners.lg,
                    shadow: true,
                    flex: [0, 2, 0],
                    article: true,
                    children: [
                      TravelImage(
                        "images/bridge.svg",
                        width: 64,
                        height: 64,
                        label: "Ella Nine Arch Bridge",
                      ),
                      TravelPanel(
                        gap: Space.xs,
                        stretch: true,
                        children: [
                          TravelPanel(
                            style: TypeScale.labelLg,
                            ink: AppColors.primary,
                            heading: true,
                            children: [TravelText("Hill Country & Coast")],
                          ),
                          TravelPanel(
                            style: TypeScale.bodySm,
                            ink: AppColors.muted,
                            children: [
                              TravelText(
                                "10–14 Jan · 3 travelers · Monitoring ON",
                              ),
                            ],
                          ),
                        ],
                      ),
                      TravelButton(
                        "k08",
                        control: 3,
                        group: 1,
                        label: "Open trip chat",
                        selected: true,
                        child: TravelPanel(
                          horizontal: true,
                          center: true,
                          middle: true,
                          width: Space.touchTarget,
                          minHeight: Space.touchTarget,
                          background: AppColors.softAccent,
                          radius: Corners.full,
                          ink: AppColors.onSoftAccent,
                          flex: [0],
                          children: [TravelIcon("arrow_forward", size: 20)],
                        ),
                      ),
                    ],
                  ),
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
                      style: TypeScale.headlineSm,
                      ink: AppColors.primary,
                      heading: true,
                      children: [TravelText("Explore by interest")],
                    ),
                    TravelButton(
                      "c05",
                      control: 4,
                      group: 3,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.sm, 0, Space.sm, 0),
                        radius: Corners.sm,
                        style: TypeScale.labelMd,
                        ink: AppColors.secondary,
                        children: [
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("All 18")],
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                TravelPanel(
                  rail: true,
                  gap: Space.sm,
                  stretch: true,
                  padding: EdgeInsets.fromLTRB(0, 0, 0, Space.xs),
                  children: [
                    TravelButton(
                      "c02",
                      control: 5,
                      group: 4,
                      child: TravelPanel(
                        horizontal: true,
                        gap: Space.xs,
                        center: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                        background: AppColors.surface,
                        border: AppColors.border,
                        radius: Corners.full,
                        flex: [0, 1],
                        children: [
                          TravelIcon(
                            "landscape",
                            size: 18,
                            color: AppColors.secondary,
                          ),
                          TravelPanel(
                            style: TypeScale.labelMd,
                            ink: AppColors.onSurface,
                            children: [TravelText("Hill Country")],
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "c02",
                      control: 6,
                      group: 4,
                      child: TravelPanel(
                        horizontal: true,
                        gap: Space.xs,
                        center: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                        background: AppColors.surface,
                        border: AppColors.border,
                        radius: Corners.full,
                        flex: [0, 1],
                        children: [
                          TravelIcon(
                            "beach_access",
                            size: 18,
                            color: AppColors.secondary,
                          ),
                          TravelPanel(
                            style: TypeScale.labelMd,
                            ink: AppColors.onSurface,
                            children: [TravelText("Beaches")],
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "c02",
                      control: 7,
                      group: 4,
                      child: TravelPanel(
                        horizontal: true,
                        gap: Space.xs,
                        center: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                        background: AppColors.surface,
                        border: AppColors.border,
                        radius: Corners.full,
                        flex: [0, 1],
                        children: [
                          TravelIcon(
                            "temple_buddhist",
                            size: 18,
                            color: AppColors.secondary,
                          ),
                          TravelPanel(
                            style: TypeScale.labelMd,
                            ink: AppColors.onSurface,
                            children: [TravelText("Heritage")],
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
                  horizontal: true,
                  center: true,
                  between: true,
                  stretch: true,
                  flex: [1],
                  children: [
                    TravelPanel(
                      style: TypeScale.headlineSm,
                      ink: AppColors.primary,
                      heading: true,
                      children: [TravelText("Good for January (Demo)")],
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
                      control: -1,
                      group: 5,
                      child: TravelPanel(
                        stretch: true,
                        background: AppColors.surface,
                        border: AppColors.border,
                        radius: Corners.lg,
                        article: true,
                        children: [
                          TravelImage(
                            "images/fort.svg",
                            height: 96,
                            label: "Galle Fort",
                          ),
                          TravelPanel(
                            gap: Space.xs,
                            stretch: true,
                            padding: EdgeInsets.all(Space.sm),
                            children: [
                              TravelPanel(
                                style: TypeScale.labelLg,
                                ink: AppColors.primary,
                                heading: true,
                                children: [TravelText("Galle Fort")],
                              ),
                              TravelPanel(
                                style: TypeScale.bodySm,
                                ink: AppColors.aiAccentText,
                                children: [TravelText("Dry season · Sunny")],
                              ),
                            ],
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "c09",
                      control: -1,
                      group: 5,
                      child: TravelPanel(
                        stretch: true,
                        background: AppColors.surface,
                        border: AppColors.border,
                        radius: Corners.lg,
                        article: true,
                        children: [
                          TravelImage(
                            "images/kandy.svg",
                            height: 96,
                            label: "Kandy Lake",
                          ),
                          TravelPanel(
                            gap: Space.xs,
                            stretch: true,
                            padding: EdgeInsets.all(Space.sm),
                            children: [
                              TravelPanel(
                                style: TypeScale.labelLg,
                                ink: AppColors.primary,
                                heading: true,
                                children: [TravelText("Kandy")],
                              ),
                              TravelPanel(
                                style: TypeScale.bodySm,
                                ink: AppColors.warningText,
                                children: [TravelText("Duruthu Poya · 13 Jan")],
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
      flex: [2, 0],
      children: [
        TravelPanel(
          horizontal: true,
          gap: Space.sm,
          center: true,
          flex: [0, 2],
          children: [
            TravelPanel(
              horizontal: true,
              center: true,
              middle: true,
              width: 36,
              minHeight: 36,
              padding: EdgeInsets.all(Space.xs),
              background: AppColors.softAccent,
              border: AppColors.border,
              radius: Corners.full,
              flex: [2],
              children: [TravelImage("brand/logo.png", label: "WANDARAYA")],
            ),
            TravelPanel(
              children: [
                TravelPanel(
                  style: TypeScale.labelMd,
                  ink: AppColors.muted,
                  children: [TravelText("Ayubowan, Nadeesha")],
                ),
                TravelButton(
                  "city",
                  control: 0,
                  group: 6,
                  child: TravelPanel(
                    horizontal: true,
                    gap: Space.xs,
                    center: true,
                    radius: Corners.sm,
                    flex: [0, 1],
                    children: [
                      TravelIcon(
                        "location_on",
                        size: 16,
                        color: AppColors.secondary,
                      ),
                      TravelPanel(
                        style: TypeScale.labelLg,
                        ink: AppColors.primary,
                        children: [TravelText("Colombo, Sri Lanka")],
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ],
        ),
        TravelButton(
          "h04",
          control: 1,
          group: 7,
          label: "Notifications",
          child: TravelPanel(
            horizontal: true,
            center: true,
            middle: true,
            width: Space.touchTarget,
            minHeight: Space.touchTarget,
            radius: Corners.full,
            ink: AppColors.onSurface,
            flex: [0],
            children: [TravelIcon("notifications", size: 22)],
          ),
        ),
      ],
    ),
    footer: TravelTabs("c01"),
  );
}
