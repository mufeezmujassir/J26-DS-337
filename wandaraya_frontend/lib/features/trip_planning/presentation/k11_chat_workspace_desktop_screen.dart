// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class K11ChatWorkspaceDesktopScreen extends StatelessWidget {
  const K11ChatWorkspaceDesktopScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "k11d",
    body: TravelPanel(
      viewport: true,
      stretch: true,
      background: AppColors.background,
      children: [
        TravelPanel(
          columns: 12,
          gap: Space.lg,
          stretch: true,
          padding: EdgeInsets.fromLTRB(
            Space.xxl,
            Space.lg,
            Space.xxl,
            Space.lg,
          ),
          spans: [8, 4],
          messages: true,
          children: [
            TravelPanel(
              between: true,
              stretch: true,
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.xl,
              children: [
                TravelPanel(
                  horizontal: true,
                  gap: Space.md,
                  center: true,
                  between: true,
                  stretch: true,
                  padding: EdgeInsets.fromLTRB(
                    Space.xl,
                    Space.md,
                    Space.xl,
                    Space.md,
                  ),
                  border: AppColors.border,
                  side: "b",
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.md,
                      center: true,
                      flex: [0, 1],
                      children: [
                        TravelImage(
                          "brand/logo.png",
                          width: 32,
                          height: 28,
                          label: "WANDARAYA assistant",
                        ),
                        TravelPanel(
                          children: [
                            TravelPanel(
                              style: TypeScale.headlineSm,
                              ink: AppColors.primary,
                              heading: true,
                              children: [
                                TravelText("Hill Country & Coast · 3 Friends"),
                              ],
                            ),
                            TravelPanel(
                              style: TypeScale.bodySm,
                              ink: AppColors.aiAccentText,
                              children: [
                                TravelText("Stage: Choose your places"),
                              ],
                            ),
                          ],
                        ),
                      ],
                    ),
                    TravelPanel(
                      padding: EdgeInsets.fromLTRB(
                        Space.md,
                        Space.xs,
                        Space.md,
                        Space.xs,
                      ),
                      background: AppColors.softAccent,
                      border: AppColors.aiAccent,
                      radius: Corners.full,
                      style: TypeScale.labelSm,
                      ink: AppColors.onSoftAccent,
                      children: [
                        TravelPanel(
                          style: TypeScale.labelSm,
                          children: [TravelText("Multilingual Active")],
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.lg,
                  stretch: true,
                  padding: EdgeInsets.all(Space.xl),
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
                            Space.lg,
                            Space.md,
                            Space.lg,
                            Space.md,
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
                      gap: Space.sm,
                      stretch: true,
                      children: [
                        TravelPanel(
                          style: TypeScale.labelSm,
                          ink: AppColors.aiAccentText,
                          children: [TravelText("WANDARAYA · 10:15 AM")],
                        ),
                        TravelPanel(
                          gap: Space.md,
                          stretch: true,
                          padding: EdgeInsets.all(Space.lg),
                          background: AppColors.softAccent,
                          border: AppColors.aiAccent,
                          radius: Corners.lg,
                          children: [
                            TravelPanel(
                              style: TypeScale.bodyMd,
                              ink: AppColors.onSoftAccent,
                              children: [
                                TravelText(
                                  "Yes! Visiting Temple of the Tooth at 07:30 leaves plenty of time for the 11:10 scenic hill-country train from Kandy to Ella. Here are two top-matched stops for your group:",
                                ),
                              ],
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
                                  article: true,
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
                                        TravelText(
                                          "Ella · Morning light · Free",
                                        ),
                                      ],
                                    ),
                                    TravelButton(
                                      "toggle",
                                      control: 1,
                                      group: 0,
                                      selected: true,
                                      child: TravelPanel(
                                        center: true,
                                        middle: true,
                                        minHeight: Space.touchTarget,
                                        margin: EdgeInsets.fromLTRB(
                                          0,
                                          Space.xs,
                                          0,
                                          0,
                                        ),
                                        background: AppColors.primary,
                                        radius: Corners.md,
                                        style: TypeScale.labelMd,
                                        ink: AppColors.onPrimary,
                                        children: [
                                          TravelPanel(
                                            style: TypeScale.labelMd,
                                            children: [
                                              TravelText("Select (3/3)"),
                                            ],
                                          ),
                                        ],
                                      ),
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
                                  article: true,
                                  children: [
                                    TravelPanel(
                                      style: TypeScale.labelLg,
                                      ink: AppColors.primary,
                                      children: [
                                        TravelText("Royal Botanical Gardens"),
                                      ],
                                    ),
                                    TravelPanel(
                                      style: TypeScale.bodySm,
                                      ink: AppColors.muted,
                                      children: [
                                        TravelText("Peradeniya · 90 min"),
                                      ],
                                    ),
                                    TravelButton(
                                      "k12",
                                      control: 2,
                                      group: 1,
                                      child: TravelPanel(
                                        center: true,
                                        middle: true,
                                        minHeight: Space.touchTarget,
                                        margin: EdgeInsets.fromLTRB(
                                          0,
                                          Space.xs,
                                          0,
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
                                            children: [
                                              TravelText("Add to shortlist"),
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
                  ],
                ),
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  center: true,
                  stretch: true,
                  padding: EdgeInsets.all(Space.lg),
                  background: AppColors.surface,
                  border: AppColors.border,
                  side: "t",
                  flex: [2, 0],
                  children: [
                    TravelField(
                      kind: "text",
                      hint: "Message group or ask WANDARAYA in English, සිංහල, or Singlish...",
                      initial: "",
                    ),
                    TravelButton(
                      "send",
                      control: 3,
                      group: 2,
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
                        children: [TravelIcon("send", size: 20)],
                      ),
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              gap: Space.lg,
              between: true,
              stretch: true,
              padding: EdgeInsets.all(Space.xl),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.xl,
              children: [
                TravelPanel(
                  gap: Space.lg,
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
                          children: [TravelText("Live Trip Brief")],
                        ),
                        TravelPanel(
                          style: TypeScale.labelSm,
                          ink: AppColors.aiAccentText,
                          children: [TravelText("Synced")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      columns: 2,
                      gap: Space.sm,
                      stretch: true,
                      children: [
                        TravelPanel(
                          stretch: true,
                          padding: EdgeInsets.all(Space.md),
                          background: AppColors.background,
                          border: AppColors.border,
                          radius: Corners.md,
                          children: [
                            TravelPanel(
                              style: TypeScale.labelSm,
                              ink: AppColors.muted,
                              children: [TravelText("Dates")],
                            ),
                            TravelPanel(
                              style: TypeScale.labelLg,
                              ink: AppColors.primary,
                              children: [TravelText("10–14 Jan")],
                            ),
                          ],
                        ),
                        TravelPanel(
                          stretch: true,
                          padding: EdgeInsets.all(Space.md),
                          background: AppColors.background,
                          border: AppColors.border,
                          radius: Corners.md,
                          children: [
                            TravelPanel(
                              style: TypeScale.labelSm,
                              ink: AppColors.muted,
                              children: [TravelText("Est. Budget")],
                            ),
                            TravelPanel(
                              style: TypeScale.labelLg,
                              ink: AppColors.primary,
                              children: [TravelText("LKR 114,300")],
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
                          children: [TravelText("Selected Places (3)")],
                        ),
                        TravelPanel(
                          stretch: true,
                          border: AppColors.border,
                          radius: Corners.md,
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
                              flex: [1, 1],
                              children: [
                                TravelPanel(
                                  style: TypeScale.bodyMd,
                                  ink: AppColors.onSurface,
                                  children: [TravelText("Temple of the Tooth")],
                                ),
                                TravelPanel(
                                  style: TypeScale.labelSm,
                                  ink: AppColors.muted,
                                  children: [TravelText("Day 1")],
                                ),
                              ],
                            ),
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
                              flex: [1, 1],
                              children: [
                                TravelPanel(
                                  style: TypeScale.bodyMd,
                                  ink: AppColors.onSurface,
                                  children: [TravelText("Nine Arch Bridge")],
                                ),
                                TravelPanel(
                                  style: TypeScale.labelSm,
                                  ink: AppColors.muted,
                                  children: [TravelText("Day 2")],
                                ),
                              ],
                            ),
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
                              flex: [1, 1],
                              children: [
                                TravelPanel(
                                  style: TypeScale.bodyMd,
                                  ink: AppColors.onSurface,
                                  children: [TravelText("Weligama Surf Point")],
                                ),
                                TravelPanel(
                                  style: TypeScale.labelSm,
                                  ink: AppColors.muted,
                                  children: [TravelText("Day 4")],
                                ),
                              ],
                            ),
                          ],
                        ),
                      ],
                    ),
                  ],
                ),
                TravelButton(
                  "k15",
                  control: 4,
                  group: 3,
                  selected: true,
                  child: TravelPanel(
                    center: true,
                    middle: true,
                    stretch: true,
                    minHeight: Space.touchTarget,
                    background: AppColors.primary,
                    radius: Corners.md,
                    style: TypeScale.labelLg,
                    ink: AppColors.onPrimary,
                    children: [
                      TravelPanel(
                        style: TypeScale.labelLg,
                        children: [TravelText("Optimize route next")],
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
      stretch: true,
      padding: EdgeInsets.fromLTRB(Space.xxl, Space.sm, Space.xxl, Space.sm),
      background: AppColors.surface,
      border: AppColors.border,
      side: "b",
      children: [
        TravelPanel(
          horizontal: true,
          gap: Space.lg,
          center: true,
          between: true,
          stretch: true,
          flex: [0, 2, 0],
          children: [
            TravelPanel(
              horizontal: true,
              gap: Space.sm,
              center: true,
              flex: [0, 1],
              children: [
                TravelImage(
                  "brand/logo.png",
                  width: 36,
                  height: 32,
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
                  group: 4,
                  child: TravelPanel(
                    horizontal: true,
                    gap: Space.sm,
                    center: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.fromLTRB(Space.lg, 0, Space.lg, 0),
                    radius: Corners.md,
                    style: TypeScale.labelLg,
                    ink: AppColors.onSurface,
                    flex: [0, 1],
                    children: [
                      TravelIcon("home", size: 20),
                      TravelPanel(
                        style: TypeScale.labelLg,
                        children: [TravelText("Home")],
                      ),
                    ],
                  ),
                ),
                TravelButton(
                  "c02",
                  control: -1,
                  group: 4,
                  child: TravelPanel(
                    horizontal: true,
                    gap: Space.sm,
                    center: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.fromLTRB(Space.lg, 0, Space.lg, 0),
                    radius: Corners.md,
                    style: TypeScale.labelLg,
                    ink: AppColors.onSurface,
                    flex: [0, 1],
                    children: [
                      TravelIcon("explore", size: 20),
                      TravelPanel(
                        style: TypeScale.labelLg,
                        children: [TravelText("Explore")],
                      ),
                    ],
                  ),
                ),
                TravelButton(
                  "k01",
                  control: -1,
                  group: 4,
                  selected: true,
                  child: TravelPanel(
                    horizontal: true,
                    gap: Space.sm,
                    center: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.fromLTRB(Space.lg, 0, Space.lg, 0),
                    background: AppColors.softAccent,
                    radius: Corners.md,
                    style: TypeScale.labelLg,
                    ink: AppColors.onSoftAccent,
                    flex: [0, 1],
                    children: [
                      TravelIcon("forum", size: 20, filled: true),
                      TravelPanel(
                        style: TypeScale.labelLg,
                        children: [TravelText("Chats")],
                      ),
                    ],
                  ),
                ),
                TravelButton(
                  "h01",
                  control: -1,
                  group: 4,
                  child: TravelPanel(
                    horizontal: true,
                    gap: Space.sm,
                    center: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.fromLTRB(Space.lg, 0, Space.lg, 0),
                    radius: Corners.md,
                    style: TypeScale.labelLg,
                    ink: AppColors.onSurface,
                    flex: [0, 1],
                    children: [
                      TravelIcon("luggage", size: 20),
                      TravelPanel(
                        style: TypeScale.labelLg,
                        children: [TravelText("Trips")],
                      ),
                    ],
                  ),
                ),
                TravelButton(
                  "h05",
                  control: -1,
                  group: 4,
                  child: TravelPanel(
                    horizontal: true,
                    gap: Space.sm,
                    center: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.fromLTRB(Space.lg, 0, Space.lg, 0),
                    radius: Corners.md,
                    style: TypeScale.labelLg,
                    ink: AppColors.onSurface,
                    flex: [0, 1],
                    children: [
                      TravelIcon("person", size: 20),
                      TravelPanel(
                        style: TypeScale.labelLg,
                        children: [TravelText("Profile")],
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
              flex: [1, 0],
              children: [
                TravelPanel(
                  horizontal: true,
                  center: true,
                  padding: EdgeInsets.fromLTRB(
                    Space.md,
                    Space.xs,
                    Space.md,
                    Space.xs,
                  ),
                  background: AppColors.surfaceVariant,
                  border: AppColors.border,
                  radius: Corners.full,
                  ink: AppColors.onSurfaceVariant,
                  flex: [1],
                  children: [
                    TravelPanel(
                      style: TypeScale.labelMd,
                      children: [TravelText("EN · සිං")],
                    ),
                  ],
                ),
                TravelButton(
                  "h04",
                  control: 0,
                  group: 5,
                  label: "Notifications",
                  child: TravelPanel(
                    horizontal: true,
                    center: true,
                    middle: true,
                    width: Space.touchTarget,
                    minHeight: Space.touchTarget,
                    border: AppColors.border,
                    radius: Corners.full,
                    ink: AppColors.onSurface,
                    flex: [0],
                    children: [TravelIcon("notifications", size: 20)],
                  ),
                ),
              ],
            ),
          ],
        ),
      ],
    ),
  );
}
