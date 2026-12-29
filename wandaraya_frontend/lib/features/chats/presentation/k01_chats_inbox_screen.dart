// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class K01ChatsInboxScreen extends StatelessWidget {
  const K01ChatsInboxScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "k01",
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
              "k03",
              control: 1,
              group: 0,
              child: TravelPanel(
                gap: Space.sm,
                padding: EdgeInsets.all(Space.lg),
                background: AppColors.surface,
                border: Color(0x6619A7A0),
                radius: Corners.lg,
                shadow: true,
                children: [
                  TravelPanel(
                    horizontal: true,
                    gap: Space.sm,
                    between: true,
                    stretch: true,
                    flex: [2, 0],
                    children: [
                      TravelPanel(
                        horizontal: true,
                        gap: Space.md,
                        center: true,
                        flex: [0, 2],
                        children: [
                          TravelPanel(
                            horizontal: true,
                            center: true,
                            middle: true,
                            width: 48,
                            minHeight: 48,
                            background: AppColors.softAccent,
                            border: Color(0x4d19A7A0),
                            radius: Corners.full,
                            ink: AppColors.primary,
                            flex: [0],
                            children: [TravelIcon("groups", size: 24)],
                          ),
                          TravelPanel(
                            children: [
                              TravelPanel(
                                horizontal: true,
                                gap: Space.xs,
                                center: true,
                                stretch: true,
                                flex: [1],
                                children: [
                                  TravelPanel(
                                    style: TypeScale.headlineSm,
                                    ink: AppColors.primary,
                                    heading: true,
                                    children: [
                                      TravelText("Hill Country & Coast"),
                                    ],
                                  ),
                                ],
                              ),
                              TravelPanel(
                                style: TypeScale.bodySm,
                                ink: AppColors.muted,
                                children: [
                                  TravelText("3 travelers · 10–14 Jan"),
                                ],
                              ),
                            ],
                          ),
                        ],
                      ),
                      TravelPanel(
                        gap: Space.xs,
                        children: [
                          TravelPanel(
                            style: TypeScale.bodySm,
                            ink: AppColors.muted,
                            children: [TravelText("10:42 AM")],
                          ),
                          TravelPanel(
                            horizontal: true,
                            center: true,
                            middle: true,
                            minHeight: 24,
                            padding: EdgeInsets.fromLTRB(
                              Space.xs,
                              0,
                              Space.xs,
                              0,
                            ),
                            background: AppColors.primary,
                            radius: Corners.full,
                            style: TypeScale.labelMd,
                            ink: AppColors.onPrimary,
                            flex: [1],
                            children: [TravelText("2")],
                          ),
                        ],
                      ),
                    ],
                  ),
                  TravelPanel(
                    style: TypeScale.bodyMd,
                    ink: AppColors.onSurface,
                    children: [
                      TravelText(
                        "WANDARAYA: Found 4 scenic stops matching your relaxed pace…",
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
                    border: AppColors.border,
                    side: "t",
                    flex: [1, 1],
                    children: [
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
                        ink: AppColors.aiAccentText,
                        children: [TravelText("Stage: Choose your places")],
                      ),
                      TravelPanel(
                        horizontal: true,
                        gap: Space.xs,
                        center: true,
                        style: TypeScale.labelMd,
                        ink: AppColors.muted,
                        flex: [0, 1],
                        children: [
                          TravelIcon(
                            "shield",
                            size: 16,
                            color: AppColors.secondary,
                          ),
                          TravelText("Group"),
                        ],
                      ),
                    ],
                  ),
                ],
              ),
            ),
            TravelButton(
              "k04",
              control: 2,
              group: 0,
              child: TravelPanel(
                gap: Space.sm,
                padding: EdgeInsets.all(Space.lg),
                background: AppColors.surface,
                border: AppColors.border,
                radius: Corners.lg,
                children: [
                  TravelPanel(
                    horizontal: true,
                    gap: Space.sm,
                    between: true,
                    stretch: true,
                    flex: [2, 0],
                    children: [
                      TravelPanel(
                        horizontal: true,
                        gap: Space.md,
                        center: true,
                        flex: [0, 2],
                        children: [
                          TravelPanel(
                            horizontal: true,
                            center: true,
                            middle: true,
                            width: 48,
                            minHeight: 48,
                            background: AppColors.primary95,
                            border: Color(0x33073B66),
                            radius: Corners.full,
                            ink: AppColors.primary,
                            flex: [0],
                            children: [TravelIcon("person", size: 24)],
                          ),
                          TravelPanel(
                            children: [
                              TravelPanel(
                                style: TypeScale.headlineSm,
                                ink: AppColors.onSurface,
                                heading: true,
                                children: [
                                  TravelText("Cultural Triangle Solo"),
                                ],
                              ),
                              TravelPanel(
                                style: TypeScale.bodySm,
                                ink: AppColors.muted,
                                children: [TravelText("Solo · Active trip")],
                              ),
                            ],
                          ),
                        ],
                      ),
                      TravelPanel(
                        style: TypeScale.bodySm,
                        ink: AppColors.muted,
                        children: [TravelText("Yesterday")],
                      ),
                    ],
                  ),
                  TravelPanel(
                    style: TypeScale.bodyMd,
                    ink: AppColors.muted,
                    children: [
                      TravelText(
                        "WANDARAYA: Monitoring weather for Sigiriya morning climb.",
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
                    border: AppColors.border,
                    side: "t",
                    flex: [1, 1],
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
                        background: AppColors.successContainer,
                        radius: Corners.full,
                        style: TypeScale.labelMd,
                        ink: AppColors.successText,
                        flex: [0, 1],
                        children: [
                          TravelIcon("radar", size: 16),
                          TravelText("Monitoring trip"),
                        ],
                      ),
                      TravelPanel(
                        style: TypeScale.labelMd,
                        ink: AppColors.muted,
                        children: [TravelText("Solo")],
                      ),
                    ],
                  ),
                ],
              ),
            ),
            TravelButton(
              "k08",
              control: 3,
              group: 0,
              child: TravelPanel(
                gap: Space.sm,
                padding: EdgeInsets.all(Space.lg),
                background: AppColors.surface,
                border: AppColors.border,
                radius: Corners.lg,
                children: [
                  TravelPanel(
                    horizontal: true,
                    gap: Space.sm,
                    between: true,
                    stretch: true,
                    flex: [2, 0],
                    children: [
                      TravelPanel(
                        horizontal: true,
                        gap: Space.md,
                        center: true,
                        flex: [0, 2],
                        children: [
                          TravelPanel(
                            horizontal: true,
                            center: true,
                            middle: true,
                            width: 48,
                            minHeight: 48,
                            background: AppColors.surfaceVariant,
                            border: AppColors.border,
                            radius: Corners.full,
                            ink: AppColors.secondary,
                            flex: [0],
                            children: [TravelIcon("beach_access", size: 24)],
                          ),
                          TravelPanel(
                            children: [
                              TravelPanel(
                                style: TypeScale.headlineSm,
                                ink: AppColors.onSurface,
                                heading: true,
                                children: [
                                  TravelText("Southern Coast Weekend"),
                                ],
                              ),
                              TravelPanel(
                                style: TypeScale.bodySm,
                                ink: AppColors.muted,
                                children: [TravelText("Solo · Draft")],
                              ),
                            ],
                          ),
                        ],
                      ),
                      TravelPanel(
                        style: TypeScale.bodySm,
                        ink: AppColors.muted,
                        children: [TravelText("2d ago")],
                      ),
                    ],
                  ),
                  TravelPanel(
                    style: TypeScale.bodyMd,
                    ink: AppColors.muted,
                    children: [
                      TravelText("Waiting for dates and starting city…"),
                    ],
                  ),
                  TravelPanel(
                    horizontal: true,
                    gap: Space.sm,
                    center: true,
                    between: true,
                    stretch: true,
                    padding: EdgeInsets.fromLTRB(0, Space.xs, 0, 0),
                    border: AppColors.border,
                    side: "t",
                    flex: [1, 1],
                    children: [
                      TravelPanel(
                        padding: EdgeInsets.fromLTRB(
                          Space.sm,
                          Space.xs,
                          Space.sm,
                          Space.xs,
                        ),
                        background: AppColors.warningContainer,
                        radius: Corners.full,
                        style: TypeScale.labelMd,
                        ink: AppColors.warningText,
                        children: [TravelText("Waiting for details")],
                      ),
                      TravelPanel(
                        style: TypeScale.labelMd,
                        ink: AppColors.muted,
                        children: [TravelText("Solo")],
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
      gap: Space.md,
      stretch: true,
      padding: EdgeInsets.fromLTRB(
        Space.pageMargin,
        Space.lg,
        Space.pageMargin,
        Space.md,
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
              horizontal: true,
              gap: Space.sm,
              center: true,
              flex: [0, 1],
              children: [
                TravelImage(
                  "brand/logo.png",
                  width: 32,
                  height: 32,
                  label: "WANDARAYA",
                ),
                TravelPanel(
                  style: TypeScale.headlineLg,
                  ink: AppColors.primary,
                  heading: true,
                  children: [TravelText("Chats")],
                ),
              ],
            ),
            TravelButton(
              "k02",
              control: 0,
              group: 1,
              selected: true,
              child: TravelPanel(
                horizontal: true,
                gap: Space.xs,
                center: true,
                minHeight: Space.touchTarget,
                padding: EdgeInsets.fromLTRB(
                  Space.md,
                  Space.xs,
                  Space.md,
                  Space.xs,
                ),
                background: AppColors.primary,
                radius: Corners.md,
                ink: AppColors.onPrimary,
                flex: [0, 1],
                children: [
                  TravelIcon("add_comment", size: 18),
                  TravelPanel(
                    style: TypeScale.labelMd,
                    children: [TravelText("New chat")],
                  ),
                ],
              ),
            ),
          ],
        ),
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
              hint: "Search trip chats or destinations…",
              initial: "",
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
          group: 2,
          child: TravelPanel(
            gap: Space.xs,
            center: true,
            middle: true,
            minHeight: Space.touchTarget,
            ink: AppColors.muted,
            children: [
              TravelIcon("home", size: 22),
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
          child: TravelPanel(
            gap: Space.xs,
            center: true,
            middle: true,
            minHeight: Space.touchTarget,
            ink: AppColors.muted,
            children: [
              TravelIcon("explore", size: 22),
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
            gap: Space.xs,
            center: true,
            middle: true,
            minHeight: Space.touchTarget,
            ink: AppColors.primary,
            children: [
              TravelIcon("chat", size: 22, filled: true),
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
            gap: Space.xs,
            center: true,
            middle: true,
            minHeight: Space.touchTarget,
            ink: AppColors.muted,
            children: [
              TravelIcon("luggage", size: 22),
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
            gap: Space.xs,
            center: true,
            middle: true,
            minHeight: Space.touchTarget,
            ink: AppColors.muted,
            children: [
              TravelIcon("person", size: 22),
              TravelPanel(
                style: TypeScale.labelMd,
                children: [TravelText("Profile")],
              ),
            ],
          ),
        ),
      ],
    ),
  );
}
