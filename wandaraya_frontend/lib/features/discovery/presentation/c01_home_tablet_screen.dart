// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class C01HomeTabletScreen extends StatelessWidget {
  const C01HomeTabletScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "c01t",
    body: TravelPanel(
      viewport: true,
      stretch: true,
      background: AppColors.background,
      children: [
        TravelPanel(
          gap: Space.xl,
          stretch: true,
          padding: EdgeInsets.all(Space.xl),
          children: [
            TravelPanel(
              gap: Space.lg,
              stretch: true,
              padding: EdgeInsets.all(Space.xl),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.xl,
              children: [
                TravelPanel(
                  columns: 12,
                  gap: Space.lg,
                  center: true,
                  stretch: true,
                  spans: [7, 5],
                  children: [
                    TravelPanel(
                      gap: Space.sm,
                      stretch: true,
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
                          ink: AppColors.onSoftAccent,
                          flex: [0, 1],
                          children: [
                            TravelIcon("auto_awesome", size: 16),
                            TravelPanel(
                              style: TypeScale.labelMd,
                              children: [
                                TravelText("Explore Sri Lanka. Intelligently."),
                              ],
                            ),
                          ],
                        ),
                        TravelPanel(
                          style: TypeScale.headlineLg,
                          ink: AppColors.primary,
                          heading: true,
                          children: [
                            TravelText(
                              "Ayubowan, Kasun! Plan your next Sri Lanka trip in one chat.",
                            ),
                          ],
                        ),
                        TravelPanel(
                          style: TypeScale.bodyMd,
                          ink: AppColors.onSurfaceVariant,
                          children: [
                            TravelText(
                              "Write in English, Sinhala, or Singlish—WANDARAYA coordinates places, trains, weather, and stays.",
                            ),
                          ],
                        ),
                      ],
                    ),
                    TravelPanel(
                      stretch: true,
                      minHeight: 176,
                      border: AppColors.border,
                      radius: Corners.lg,
                      children: [
                        TravelImage(
                          "images/onboarding_tea_country.png",
                          height: 176,
                          label: "Sri Lanka tea country hills",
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
                  flex: [2, 0],
                  children: [
                    TravelField(
                      kind: "text",
                      hint: "e.g., 5 days in Kandy, Ella & Weligama for 3 friends...",
                      initial: "",
                    ),
                    TravelButton(
                      "k02",
                      control: 0,
                      group: 0,
                      selected: true,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.xl, 0, Space.xl, 0),
                        background: AppColors.primary,
                        radius: Corners.md,
                        style: TypeScale.labelLg,
                        ink: AppColors.onPrimary,
                        children: [
                          TravelPanel(
                            style: TypeScale.labelLg,
                            children: [TravelText("Start Trip Chat")],
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              columns: 2,
              gap: Space.lg,
              stretch: true,
              children: [
                TravelPanel(
                  gap: Space.md,
                  between: true,
                  stretch: true,
                  padding: EdgeInsets.all(Space.lg),
                  background: AppColors.surface,
                  border: AppColors.border,
                  radius: Corners.lg,
                  article: true,
                  children: [
                    TravelPanel(
                      gap: Space.xs,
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
                              style: TypeScale.labelMd,
                              ink: AppColors.aiAccentText,
                              children: [TravelText("Active Trip · Plan v1.1")],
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
                              style: TypeScale.labelSm,
                              ink: AppColors.onSuccessContainer,
                              children: [TravelText("Confirmed")],
                            ),
                          ],
                        ),
                        TravelPanel(
                          style: TypeScale.headlineSm,
                          ink: AppColors.primary,
                          heading: true,
                          children: [TravelText("Hill Country & Coast")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodyMd,
                          ink: AppColors.onSurfaceVariant,
                          children: [
                            TravelText("10–14 Jan 2026 · LKR 114,300"),
                          ],
                        ),
                      ],
                    ),
                    TravelButton(
                      "h02",
                      control: 1,
                      group: 1,
                      selected: true,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        stretch: true,
                        minHeight: Space.touchTarget,
                        background: AppColors.softAccent,
                        radius: Corners.md,
                        style: TypeScale.labelLg,
                        ink: AppColors.onSoftAccent,
                        children: [
                          TravelPanel(
                            style: TypeScale.labelLg,
                            children: [TravelText("Open Trip Explorer")],
                          ),
                        ],
                      ),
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
                  radius: Corners.lg,
                  article: true,
                  children: [
                    TravelPanel(
                      gap: Space.xs,
                      stretch: true,
                      children: [
                        TravelPanel(
                          horizontal: true,
                          center: true,
                          between: true,
                          stretch: true,
                          flex: [1, 0],
                          children: [
                            TravelPanel(
                              style: TypeScale.labelMd,
                              ink: AppColors.warningText,
                              children: [TravelText("Poya & Weather Watch")],
                            ),
                            TravelIcon(
                              "partly_cloudy_day",
                              size: 20,
                              color: AppColors.secondary,
                            ),
                          ],
                        ),
                        TravelPanel(
                          style: TypeScale.headlineSm,
                          ink: AppColors.primary,
                          heading: true,
                          children: [TravelText("Duruthu Poya · 13 Jan")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodyMd,
                          ink: AppColors.onSurfaceVariant,
                          children: [
                            TravelText(
                              "Clear Ella mornings; holiday transit schedules apply on 13 Jan.",
                            ),
                          ],
                        ),
                      ],
                    ),
                    TravelButton(
                      "c11",
                      control: 2,
                      group: 2,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        stretch: true,
                        minHeight: Space.touchTarget,
                        background: AppColors.surface,
                        border: AppColors.border,
                        radius: Corners.md,
                        style: TypeScale.labelLg,
                        ink: AppColors.primary,
                        children: [
                          TravelPanel(
                            style: TypeScale.labelLg,
                            children: [TravelText("View Context")],
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              gap: Space.md,
              stretch: true,
              children: [
                TravelPanel(
                  style: TypeScale.headlineMd,
                  ink: AppColors.primary,
                  heading: true,
                  children: [TravelText("Featured Sri Lanka Stops")],
                ),
                TravelPanel(
                  columns: 2,
                  gap: Space.lg,
                  stretch: true,
                  children: [
                    TravelPanel(
                      stretch: true,
                      background: AppColors.surface,
                      border: AppColors.border,
                      radius: Corners.lg,
                      article: true,
                      children: [
                        TravelImage(
                          "images/kandy.svg",
                          height: 144,
                          label: "Temple of the Tooth Relic in Kandy",
                        ),
                        TravelPanel(
                          gap: Space.xs,
                          stretch: true,
                          padding: EdgeInsets.all(Space.lg),
                          children: [
                            TravelPanel(
                              style: TypeScale.headlineSm,
                              ink: AppColors.primary,
                              heading: true,
                              children: [
                                TravelText("Temple of the Tooth Relic"),
                              ],
                            ),
                            TravelPanel(
                              style: TypeScale.bodySm,
                              ink: AppColors.muted,
                              children: [
                                TravelText("Kandy · Cultural Heritage"),
                              ],
                            ),
                          ],
                        ),
                      ],
                    ),
                    TravelPanel(
                      stretch: true,
                      background: AppColors.surface,
                      border: AppColors.border,
                      radius: Corners.lg,
                      article: true,
                      children: [
                        TravelImage(
                          "images/fort.svg",
                          height: 144,
                          label: "Galle Dutch Fort ramparts",
                        ),
                        TravelPanel(
                          gap: Space.xs,
                          stretch: true,
                          padding: EdgeInsets.all(Space.lg),
                          children: [
                            TravelPanel(
                              style: TypeScale.headlineSm,
                              ink: AppColors.primary,
                              heading: true,
                              children: [TravelText("Galle Dutch Fort")],
                            ),
                            TravelPanel(
                              style: TypeScale.bodySm,
                              ink: AppColors.muted,
                              children: [
                                TravelText("Southern Coast · UNESCO Heritage"),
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
                  TravelIcon("home", size: 18, filled: true),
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
                  TravelIcon("forum", size: 18),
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
