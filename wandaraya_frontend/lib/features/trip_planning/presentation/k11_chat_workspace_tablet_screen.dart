// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class K11ChatWorkspaceTabletScreen extends StatelessWidget {
  const K11ChatWorkspaceTabletScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "k11t",
    body: TravelPanel(
      viewport: true,
      stretch: true,
      background: AppColors.background,
      children: [
        TravelPanel(
          columns: 12,
          gap: Space.md,
          stretch: true,
          padding: EdgeInsets.fromLTRB(Space.xl, Space.lg, Space.xl, Space.lg),
          spans: [8, 4],
          messages: true,
          children: [
            TravelPanel(
              between: true,
              stretch: true,
              minHeight: 760,
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.xl,
              children: [
                TravelPanel(
                  horizontal: true,
                  center: true,
                  between: true,
                  stretch: true,
                  padding: EdgeInsets.fromLTRB(
                    Space.lg,
                    Space.md,
                    Space.lg,
                    Space.md,
                  ),
                  border: AppColors.border,
                  side: "b",
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      children: [
                        TravelPanel(
                          style: TypeScale.headlineSm,
                          ink: AppColors.primary,
                          heading: true,
                          children: [TravelText("Hill Country & Coast")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.aiAccentText,
                          children: [TravelText("Stage: Choose your places")],
                        ),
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
                      border: AppColors.aiAccent,
                      radius: Corners.full,
                      style: TypeScale.labelSm,
                      ink: AppColors.onSoftAccent,
                      children: [TravelText("EN · සිං")],
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.md,
                  stretch: true,
                  padding: EdgeInsets.all(Space.lg),
                  background: AppColors.background,
                  children: [
                    TravelPanel(
                      gap: Space.xs,
                      stretch: true,
                      children: [
                        TravelPanel(
                          style: TypeScale.labelSm,
                          ink: AppColors.muted,
                          children: [TravelText("Nethmi · 10:14 AM")],
                        ),
                        TravelPanel(
                          stretch: true,
                          padding: EdgeInsets.fromLTRB(
                            Space.md,
                            Space.sm,
                            Space.md,
                            Space.sm,
                          ),
                          background: AppColors.primary,
                          radius: Corners.lg,
                          ink: AppColors.onPrimary,
                          children: [
                            TravelPanel(
                              style: TypeScale.sinhalaBody,
                              children: [
                                TravelText(
                                  "Kandy එකේ temple ගිහින් Ella වල train ride එකට time තියෙයිද?",
                                ),
                              ],
                            ),
                          ],
                        ),
                      ],
                    ),
                    TravelPanel(
                      gap: Space.xs,
                      stretch: true,
                      children: [
                        TravelPanel(
                          style: TypeScale.labelSm,
                          ink: AppColors.aiAccentText,
                          children: [TravelText("WANDARAYA · 10:15 AM")],
                        ),
                        TravelPanel(
                          gap: Space.sm,
                          stretch: true,
                          padding: EdgeInsets.all(Space.md),
                          background: AppColors.softAccent,
                          border: AppColors.aiAccent,
                          radius: Corners.lg,
                          children: [
                            TravelPanel(
                              style: TypeScale.bodyMd,
                              ink: AppColors.onSoftAccent,
                              children: [
                                TravelText(
                                  "Yes! 07:30 at Temple of the Tooth leaves plenty of time for the 11:10 scenic train to Ella.",
                                ),
                              ],
                            ),
                            TravelPanel(
                              horizontal: true,
                              gap: Space.sm,
                              center: true,
                              between: true,
                              stretch: true,
                              padding: EdgeInsets.all(Space.md),
                              background: AppColors.surface,
                              border: AppColors.border,
                              radius: Corners.md,
                              flex: [1, 1],
                              children: [
                                TravelPanel(
                                  children: [
                                    TravelPanel(
                                      style: TypeScale.labelLg,
                                      ink: AppColors.primary,
                                      children: [
                                        TravelText("Nine Arch Bridge"),
                                      ],
                                    ),
                                    TravelPanel(
                                      style: TypeScale.bodySm,
                                      ink: AppColors.muted,
                                      children: [
                                        TravelText("Ella · Morning · Free"),
                                      ],
                                    ),
                                  ],
                                ),
                                TravelButton(
                                  "toggle",
                                  control: 0,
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
                                        children: [TravelText("Select")],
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
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  center: true,
                  stretch: true,
                  padding: EdgeInsets.all(Space.md),
                  background: AppColors.surface,
                  border: AppColors.border,
                  side: "t",
                  flex: [2, 0],
                  children: [
                    TravelField(
                      kind: "text",
                      hint: "Message group or WANDARAYA...",
                      initial: "",
                    ),
                    TravelButton(
                      "send",
                      control: 1,
                      group: 1,
                      label: "Send message",
                      selected: true,
                      child: TravelPanel(
                        horizontal: true,
                        center: true,
                        middle: true,
                        width: Space.touchTarget,
                        minHeight: Space.touchTarget,
                        background: AppColors.primary,
                        radius: Corners.full,
                        ink: AppColors.onPrimary,
                        flex: [0],
                        children: [TravelIcon("send", size: 18)],
                      ),
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              gap: Space.md,
              between: true,
              stretch: true,
              padding: EdgeInsets.all(Space.lg),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.xl,
              children: [
                TravelPanel(
                  gap: Space.md,
                  stretch: true,
                  children: [
                    TravelPanel(
                      style: TypeScale.headlineSm,
                      ink: AppColors.primary,
                      heading: true,
                      children: [TravelText("Trip Brief")],
                    ),
                    TravelPanel(
                      gap: Space.xs,
                      stretch: true,
                      padding: EdgeInsets.all(Space.md),
                      background: AppColors.background,
                      border: AppColors.border,
                      radius: Corners.md,
                      children: [
                        TravelPanel(
                          style: TypeScale.labelSm,
                          ink: AppColors.muted,
                          children: [TravelText("10–14 Jan · 3 Friends")],
                        ),
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.primary,
                          children: [TravelText("LKR 114,300")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      gap: Space.xs,
                      stretch: true,
                      children: [
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.primary,
                          children: [TravelText("Selected (3)")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.onSurface,
                          children: [TravelText("1. Temple of the Tooth")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.onSurface,
                          children: [TravelText("2. Nine Arch Bridge")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.onSurface,
                          children: [TravelText("3. Weligama Surf Point")],
                        ),
                      ],
                    ),
                  ],
                ),
                TravelButton(
                  "k15",
                  control: 2,
                  group: 2,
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
                        children: [TravelText("Optimize route")],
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
              group: 3,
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
              group: 3,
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
              group: 3,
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
                  TravelIcon("forum", size: 18, filled: true),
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
              group: 3,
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
              group: 3,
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
