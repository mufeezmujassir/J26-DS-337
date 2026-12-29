// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class C01HomeDesktopScreen extends StatelessWidget {
  const C01HomeDesktopScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "c01d",
    body: TravelPanel(
      viewport: true,
      stretch: true,
      background: AppColors.background,
      children: [
        TravelPanel(
          gap: Space.xxl,
          stretch: true,
          padding: EdgeInsets.fromLTRB(
            Space.xxl,
            Space.xl,
            Space.xxl,
            Space.xl,
          ),
          children: [
            TravelPanel(
              columns: 12,
              gap: Space.xl,
              stretch: true,
              spans: [7, 5],
              children: [
                TravelPanel(
                  gap: Space.lg,
                  between: true,
                  stretch: true,
                  padding: EdgeInsets.all(Space.xxl),
                  background: AppColors.surface,
                  border: AppColors.border,
                  radius: Corners.xl,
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
                              "Ayubowan, Kasun! Plan your next Sri Lanka journey in one chat.",
                            ),
                          ],
                        ),
                        TravelPanel(
                          style: TypeScale.bodyLg,
                          ink: AppColors.onSurfaceVariant,
                          children: [
                            TravelText(
                              "Describe your dates, group vibe, or regions in English, Sinhala, or Singlish. WANDARAYA coordinates places, train routes, weather, and stays together.",
                            ),
                          ],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      gap: Space.md,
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
                          control: 1,
                          group: 0,
                          selected: true,
                          child: TravelPanel(
                            horizontal: true,
                            gap: Space.sm,
                            center: true,
                            minHeight: Space.touchTarget,
                            padding: EdgeInsets.fromLTRB(
                              Space.xl,
                              0,
                              Space.xl,
                              0,
                            ),
                            background: AppColors.primary,
                            radius: Corners.md,
                            style: TypeScale.labelLg,
                            ink: AppColors.onPrimary,
                            flex: [0, 1],
                            children: [
                              TravelIcon(
                                "auto_awesome",
                                size: 20,
                                color: AppColors.aiAccent,
                              ),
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
                  stretch: true,
                  minHeight: 260,
                  border: AppColors.border,
                  radius: Corners.xl,
                  children: [
                    TravelImage(
                      "images/onboarding_tea_country.png",
                      label: "Scenic Sri Lanka highlands and tea country",
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              columns: 3,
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
                              horizontal: true,
                              center: true,
                              padding: EdgeInsets.fromLTRB(
                                Space.sm,
                                Space.xs,
                                Space.sm,
                                Space.xs,
                              ),
                              background: AppColors.successContainer,
                              radius: Corners.full,
                              ink: AppColors.onSuccessContainer,
                              flex: [1],
                              children: [
                                TravelPanel(
                                  style: TypeScale.labelSm,
                                  children: [TravelText("Confirmed")],
                                ),
                              ],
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
                            TravelText(
                              "10–14 Jan 2026 · 3 Friends · LKR 114,300",
                            ),
                          ],
                        ),
                      ],
                    ),
                    TravelButton(
                      "h02",
                      control: 2,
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
                              ink: AppColors.muted,
                              children: [TravelText("Weather Watch")],
                            ),
                            TravelIcon(
                              "partly_cloudy_day",
                              size: 22,
                              color: AppColors.secondary,
                            ),
                          ],
                        ),
                        TravelPanel(
                          style: TypeScale.headlineSm,
                          ink: AppColors.primary,
                          heading: true,
                          children: [TravelText("Ella Ridge Morning Window")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodyMd,
                          ink: AppColors.onSurfaceVariant,
                          children: [
                            TravelText(
                              "Clear views 06:30–11:30; light mist possible after 15:00.",
                            ),
                          ],
                        ),
                      ],
                    ),
                    TravelButton(
                      "c11",
                      control: 3,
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
                            children: [TravelText("View Weather Context")],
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
                              children: [TravelText("Holiday Advisory")],
                            ),
                            TravelIcon(
                              "brightness_7",
                              size: 22,
                              color: AppColors.warningText,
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
                              "Holiday transit schedules and temple dress-code guidance apply.",
                            ),
                          ],
                        ),
                      ],
                    ),
                    TravelButton(
                      "c12",
                      control: 4,
                      group: 3,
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
                            children: [TravelText("Open Poya Calendar")],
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
                  horizontal: true,
                  center: true,
                  between: true,
                  stretch: true,
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      style: TypeScale.headlineMd,
                      ink: AppColors.primary,
                      heading: true,
                      children: [TravelText("Curated Sri Lanka Destinations")],
                    ),
                    TravelButton(
                      "c02",
                      control: 5,
                      group: 4,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        style: TypeScale.labelLg,
                        ink: AppColors.secondary,
                        children: [
                          TravelPanel(
                            style: TypeScale.labelLg,
                            children: [TravelText("Explore all places")],
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                TravelPanel(
                  columns: 3,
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
                          height: 176,
                          label: "Kandy Temple of the Sacred Tooth Relic",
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
                                TravelText(
                                  "Kandy · Cultural Heritage · 2–3 hrs",
                                ),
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
                          "images/onboarding_tea_country.png",
                          height: 176,
                          label: "Ella misty tea hills and eco lodge",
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
                                TravelText("Nine Arch Bridge & Ella Ridge"),
                              ],
                            ),
                            TravelPanel(
                              style: TypeScale.bodySm,
                              ink: AppColors.muted,
                              children: [
                                TravelText(
                                  "Ella · Scenic Rail & Hike · Morning",
                                ),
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
                          height: 176,
                          label: "Galle Dutch Fort coastal ramparts",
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
                                TravelText(
                                  "Southern Coast · UNESCO Fort · Sunset",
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
                  group: 5,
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
                      TravelIcon("home", size: 20, filled: true),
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
                  group: 5,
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
                  group: 5,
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
                      TravelIcon("forum", size: 20),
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
                  group: 5,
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
                  group: 5,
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
                  group: 6,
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
