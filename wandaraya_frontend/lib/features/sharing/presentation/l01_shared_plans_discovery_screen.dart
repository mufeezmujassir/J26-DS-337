// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class L01SharedPlansDiscoveryScreen extends StatelessWidget {
  const L01SharedPlansDiscoveryScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "l01",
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
              "l02",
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
                  TravelImage(
                    "images/onboarding_tea_country.png",
                    height: 144,
                    label: "Tea Hills Slow Escape",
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
                            style: TypeScale.labelMd,
                            ink: AppColors.aiAccentText,
                            children: [
                              TravelText("By Nadeesha P. (Consented)"),
                            ],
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
                            children: [TravelText("Public")],
                          ),
                        ],
                      ),
                      TravelPanel(
                        style: TypeScale.headlineSm,
                        ink: AppColors.primary,
                        heading: true,
                        children: [TravelText("Hill Country & Southern Coast")],
                      ),
                      TravelPanel(
                        style: TypeScale.bodySm,
                        ink: AppColors.muted,
                        children: [
                          TravelText(
                            "5 days · 8 stops · Est. LKR 114,300 · Updated Today",
                          ),
                        ],
                      ),
                      TravelPanel(
                        columns: 2,
                        gap: Space.sm,
                        stretch: true,
                        padding: EdgeInsets.fromLTRB(0, Space.sm, 0, 0),
                        children: [
                          TravelButton(
                            "j15",
                            control: 3,
                            group: 0,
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
                              background: AppColors.primary,
                              radius: Corners.md,
                              style: TypeScale.labelMd,
                              ink: AppColors.onPrimary,
                              children: [
                                TravelPanel(
                                  style: TypeScale.labelMd,
                                  children: [TravelText("Use this plan")],
                                ),
                              ],
                            ),
                          ),
                          TravelButton(
                            "l02",
                            control: 4,
                            group: 0,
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
                              background: AppColors.surface,
                              border: AppColors.border,
                              radius: Corners.md,
                              style: TypeScale.labelMd,
                              ink: AppColors.primary,
                              children: [
                                TravelPanel(
                                  style: TypeScale.labelMd,
                                  children: [TravelText("Preview")],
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
              "l02",
              control: -1,
              group: 1,
              child: TravelPanel(
                gap: Space.xs,
                stretch: true,
                padding: EdgeInsets.all(Space.md),
                background: AppColors.surface,
                border: AppColors.border,
                radius: Corners.lg,
                shadow: true,
                article: true,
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
                        children: [TravelText("Shared anonymously")],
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
                        children: [TravelText("Public")],
                      ),
                    ],
                  ),
                  TravelPanel(
                    style: TypeScale.headlineSm,
                    ink: AppColors.primary,
                    heading: true,
                    children: [TravelText("2-Day Kandy Cultural Loop")],
                  ),
                  TravelPanel(
                    style: TypeScale.bodySm,
                    ink: AppColors.muted,
                    children: [
                      TravelText(
                        "2 days · 4 stops · Est. LKR 38,000 · Updated 2 days ago",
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
              children: [TravelText("Sanitized Public")],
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
              control: 0,
              group: 2,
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
              control: 1,
              group: 2,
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
              control: 2,
              group: 2,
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
                    children: [TravelText("Shared plans")],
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
          group: 3,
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
          group: 3,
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
          group: 3,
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
          group: 3,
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
          group: 3,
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
