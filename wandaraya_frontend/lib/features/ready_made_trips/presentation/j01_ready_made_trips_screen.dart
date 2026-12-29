// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class J01ReadyMadeTripsScreen extends StatelessWidget {
  const J01ReadyMadeTripsScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "j01",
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
              "j07",
              control: -1,
              group: 2,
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
                        "images/onboarding_tea_country.png",
                        height: 160,
                        label: "Hill Country and Coast template",
                      ),
                      TravelPanel(
                        overlay: Alignment.topRight,
                        padding: EdgeInsets.fromLTRB(
                          Space.sm,
                          Space.xs,
                          Space.sm,
                          Space.xs,
                        ),
                        background: AppColors.surface,
                        border: AppColors.border,
                        radius: Corners.full,
                        style: TypeScale.labelMd,
                        ink: AppColors.primary,
                        children: [TravelText("Editorial Template")],
                      ),
                      TravelButton(
                        "toggle",
                        control: 7,
                        group: 0,
                        label: "Save template",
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
                        style: TypeScale.headlineSm,
                        ink: AppColors.primary,
                        heading: true,
                        children: [
                          TravelText("5-Day Hill Country & Southern Coast"),
                        ],
                      ),
                      TravelPanel(
                        style: TypeScale.bodySm,
                        ink: AppColors.muted,
                        children: [
                          TravelText(
                            "Colombo start · 8 stops · Est. LKR 112,500 (Demo)",
                          ),
                        ],
                      ),
                      TravelPanel(
                        horizontal: true,
                        gap: Space.sm,
                        center: true,
                        between: true,
                        stretch: true,
                        padding: EdgeInsets.fromLTRB(0, Space.xs, 0, 0),
                        flex: [1, 1],
                        children: [
                          TravelPanel(
                            style: TypeScale.labelMd,
                            ink: AppColors.aiAccentText,
                            children: [TravelText("Kandy · Ella · Galle")],
                          ),
                          TravelButton(
                            "j07",
                            control: 8,
                            group: 1,
                            selected: true,
                            child: TravelPanel(
                              center: true,
                              middle: true,
                              minHeight: Space.touchTarget,
                              padding: EdgeInsets.fromLTRB(
                                Space.md,
                                0,
                                Space.md,
                                0,
                              ),
                              background: AppColors.softAccent,
                              radius: Corners.md,
                              style: TypeScale.labelMd,
                              ink: AppColors.onSoftAccent,
                              children: [
                                TravelPanel(
                                  style: TypeScale.labelMd,
                                  children: [TravelText("Preview plan")],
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
            ),
            TravelButton(
              "j07",
              control: -1,
              group: 2,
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
                        height: 144,
                        label: "Southern Heritage Coast template",
                      ),
                      TravelPanel(
                        overlay: Alignment.topRight,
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
                        children: [TravelText("AI-Suggested")],
                      ),
                    ],
                  ),
                  TravelPanel(
                    gap: Space.xs,
                    stretch: true,
                    padding: EdgeInsets.all(Space.md),
                    children: [
                      TravelPanel(
                        style: TypeScale.headlineSm,
                        ink: AppColors.primary,
                        heading: true,
                        children: [TravelText("3-Day Southern Coast & Fort")],
                      ),
                      TravelPanel(
                        style: TypeScale.bodySm,
                        ink: AppColors.muted,
                        children: [
                          TravelText(
                            "Colombo start · 5 stops · Est. LKR 64,000 (Demo)",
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
              "k02",
              control: 0,
              group: 3,
              selected: true,
              child: TravelPanel(
                horizontal: true,
                gap: Space.xs,
                center: true,
                minHeight: Space.touchTarget,
                padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                background: AppColors.primary,
                radius: Corners.full,
                style: TypeScale.labelMd,
                ink: AppColors.onPrimary,
                flex: [0, 1],
                children: [
                  TravelIcon(
                    "auto_awesome",
                    size: 18,
                    color: AppColors.aiAccent,
                  ),
                  TravelPanel(
                    style: TypeScale.labelMd,
                    children: [TravelText("Create with AI")],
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
                    children: [TravelText("Places")],
                  ),
                ],
              ),
            ),
            TravelButton(
              "j01",
              control: 2,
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
          rail: true,
          gap: Space.xs,
          stretch: true,
          padding: EdgeInsets.fromLTRB(0, 0, 0, Space.xs),
          children: [
            TravelButton(
              "pick",
              control: 4,
              group: 5,
              selected: true,
              child: TravelPanel(
                center: true,
                middle: true,
                minHeight: Space.touchTarget,
                padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                background: AppColors.softAccent,
                border: AppColors.aiAccent,
                radius: Corners.full,
                style: TypeScale.labelMd,
                ink: AppColors.onSoftAccent,
                children: [
                  TravelPanel(
                    style: TypeScale.labelMd,
                    children: [TravelText("All templates")],
                  ),
                ],
              ),
            ),
            TravelButton(
              "pick",
              control: 5,
              group: 5,
              child: TravelPanel(
                center: true,
                middle: true,
                minHeight: Space.touchTarget,
                padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                background: AppColors.surface,
                border: AppColors.border,
                radius: Corners.full,
                style: TypeScale.labelMd,
                ink: AppColors.onSurface,
                children: [
                  TravelPanel(
                    style: TypeScale.labelMd,
                    children: [TravelText("2–3 days")],
                  ),
                ],
              ),
            ),
            TravelButton(
              "pick",
              control: 6,
              group: 5,
              child: TravelPanel(
                center: true,
                middle: true,
                minHeight: Space.touchTarget,
                padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                background: AppColors.surface,
                border: AppColors.border,
                radius: Corners.full,
                style: TypeScale.labelMd,
                ink: AppColors.onSurface,
                children: [
                  TravelPanel(
                    style: TypeScale.labelMd,
                    children: [TravelText("4–7 days")],
                  ),
                ],
              ),
            ),
          ],
        ),
      ],
    ),
    footer: TravelPanel(
      columns: 5,
      stretch: true,
      padding: EdgeInsets.fromLTRB(Space.sm, Space.xs, Space.sm, Space.xs),
      background: AppColors.surface,
      border: AppColors.border,
      side: "t",
      children: [
        TravelButton(
          "c01",
          control: -1,
          group: 6,
          child: TravelPanel(
            gap: Space.xs,
            center: true,
            middle: true,
            minHeight: Space.touchTarget,
            radius: Corners.md,
            ink: AppColors.muted,
            children: [
              TravelIcon("home", size: 22),
              TravelPanel(
                style: TypeScale.labelSm,
                children: [TravelText("Home")],
              ),
            ],
          ),
        ),
        TravelButton(
          "c02",
          control: -1,
          group: 6,
          child: TravelPanel(
            gap: Space.xs,
            center: true,
            middle: true,
            minHeight: Space.touchTarget,
            radius: Corners.md,
            ink: AppColors.primary,
            children: [
              TravelIcon("explore", size: 22, filled: true),
              TravelPanel(
                style: TypeScale.labelSm,
                children: [TravelText("Explore")],
              ),
            ],
          ),
        ),
        TravelButton(
          "k01",
          control: -1,
          group: 6,
          child: TravelPanel(
            gap: Space.xs,
            center: true,
            middle: true,
            minHeight: Space.touchTarget,
            radius: Corners.md,
            ink: AppColors.muted,
            children: [
              TravelIcon("chat_bubble", size: 22),
              TravelPanel(
                style: TypeScale.labelSm,
                children: [TravelText("Chats")],
              ),
            ],
          ),
        ),
        TravelButton(
          "h01",
          control: -1,
          group: 6,
          child: TravelPanel(
            gap: Space.xs,
            center: true,
            middle: true,
            minHeight: Space.touchTarget,
            radius: Corners.md,
            ink: AppColors.muted,
            children: [
              TravelIcon("luggage", size: 22),
              TravelPanel(
                style: TypeScale.labelSm,
                children: [TravelText("Trips")],
              ),
            ],
          ),
        ),
        TravelButton(
          "h05",
          control: -1,
          group: 6,
          child: TravelPanel(
            gap: Space.xs,
            center: true,
            middle: true,
            minHeight: Space.touchTarget,
            radius: Corners.md,
            ink: AppColors.muted,
            children: [
              TravelIcon("person", size: 22),
              TravelPanel(
                style: TypeScale.labelSm,
                children: [TravelText("Profile")],
              ),
            ],
          ),
        ),
      ],
    ),
  );
}
