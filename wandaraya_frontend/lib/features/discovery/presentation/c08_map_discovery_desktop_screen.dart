// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class C08MapDiscoveryDesktopScreen extends StatelessWidget {
  const C08MapDiscoveryDesktopScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "c08d",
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
          spans: [5, 7],
          children: [
            TravelPanel(
              gap: Space.md,
              stretch: true,
              children: [
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  center: true,
                  stretch: true,
                  flex: [2, 0],
                  children: [
                    TravelField(
                      kind: "search",
                      hint: "Search Sri Lanka places...",
                      initial: "",
                    ),
                    TravelButton(
                      "c07",
                      control: 1,
                      group: 0,
                      child: TravelPanel(
                        horizontal: true,
                        gap: Space.xs,
                        center: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.lg, 0, Space.lg, 0),
                        background: AppColors.surface,
                        border: AppColors.border,
                        radius: Corners.md,
                        style: TypeScale.labelMd,
                        ink: AppColors.primary,
                        flex: [0, 1],
                        children: [
                          TravelIcon("tune", size: 18),
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Filters")],
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                TravelPanel(
                  wrap: true,
                  gap: Space.sm,
                  stretch: true,
                  children: [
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
                      style: TypeScale.labelMd,
                      ink: AppColors.onSoftAccent,
                      children: [TravelText("Hill Country")],
                    ),
                    TravelPanel(
                      padding: EdgeInsets.fromLTRB(
                        Space.md,
                        Space.xs,
                        Space.md,
                        Space.xs,
                      ),
                      background: AppColors.surface,
                      border: AppColors.border,
                      radius: Corners.full,
                      style: TypeScale.labelMd,
                      ink: AppColors.onSurface,
                      children: [TravelText("Weather-fit: Jan")],
                    ),
                    TravelPanel(
                      padding: EdgeInsets.fromLTRB(
                        Space.md,
                        Space.xs,
                        Space.md,
                        Space.xs,
                      ),
                      background: AppColors.surface,
                      border: AppColors.border,
                      radius: Corners.full,
                      style: TypeScale.labelMd,
                      ink: AppColors.onSurface,
                      children: [TravelText("Scenic Rail")],
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.sm,
                  stretch: true,
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.md,
                      center: true,
                      stretch: true,
                      padding: EdgeInsets.all(Space.lg),
                      background: AppColors.softAccent,
                      border: AppColors.aiAccent,
                      radius: Corners.lg,
                      flex: [0, 2],
                      article: true,
                      children: [
                        TravelImage(
                          "images/bridge.svg",
                          width: 80,
                          height: 80,
                          label: "Nine Arch Bridge in Ella",
                        ),
                        TravelPanel(
                          gap: Space.xs,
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
                                  style: TypeScale.headlineSm,
                                  ink: AppColors.onSoftAccent,
                                  heading: true,
                                  children: [
                                    TravelText("Nine Arch Bridge, Ella"),
                                  ],
                                ),
                                TravelPanel(
                                  style: TypeScale.labelSm,
                                  ink: AppColors.aiAccentText,
                                  children: [TravelText("Selected")],
                                ),
                              ],
                            ),
                            TravelPanel(
                              style: TypeScale.bodySm,
                              ink: AppColors.onSoftAccent,
                              children: [
                                TravelText(
                                  "Best: 07:00–09:30 · Free entry · Clear morning forecast",
                                ),
                              ],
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
                      padding: EdgeInsets.all(Space.lg),
                      background: AppColors.surface,
                      border: AppColors.border,
                      radius: Corners.lg,
                      flex: [0, 2],
                      article: true,
                      children: [
                        TravelImage(
                          "images/kandy.svg",
                          width: 80,
                          height: 80,
                          label: "Temple of the Sacred Tooth Relic in Kandy",
                        ),
                        TravelPanel(
                          gap: Space.xs,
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
                                  "Kandy · LKR 2,000 · Dress code required",
                                ),
                              ],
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
                      padding: EdgeInsets.all(Space.lg),
                      background: AppColors.surface,
                      border: AppColors.border,
                      radius: Corners.lg,
                      flex: [0, 2],
                      article: true,
                      children: [
                        TravelImage(
                          "images/coast.svg",
                          width: 80,
                          height: 80,
                          label: "Weligama Bay surf beach",
                        ),
                        TravelPanel(
                          gap: Space.xs,
                          children: [
                            TravelPanel(
                              style: TypeScale.headlineSm,
                              ink: AppColors.primary,
                              heading: true,
                              children: [TravelText("Weligama Bay Surf Point")],
                            ),
                            TravelPanel(
                              style: TypeScale.bodySm,
                              ink: AppColors.muted,
                              children: [
                                TravelText(
                                  "Southern Coast · Sunny 30°C · Beginner surf",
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
              between: true,
              stretch: true,
              minHeight: 760,
              padding: EdgeInsets.all(Space.xl),
              background: AppColors.secondary95,
              border: AppColors.border,
              radius: Corners.xl,
              children: [
                TravelPanel(
                  horizontal: true,
                  center: true,
                  between: true,
                  stretch: true,
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      padding: EdgeInsets.fromLTRB(
                        Space.lg,
                        Space.sm,
                        Space.lg,
                        Space.sm,
                      ),
                      background: AppColors.surface,
                      border: AppColors.border,
                      radius: Corners.md,
                      flex: [0, 1],
                      children: [
                        TravelIcon("map", size: 18, color: AppColors.secondary),
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.primary,
                          children: [
                            TravelText(
                              "Sri Lanka Route Corridor · Kandy → Ella → Weligama",
                            ),
                          ],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      gap: Space.xs,
                      center: true,
                      flex: [1],
                      children: [
                        TravelPanel(
                          padding: EdgeInsets.fromLTRB(
                            Space.md,
                            Space.xs,
                            Space.md,
                            Space.xs,
                          ),
                          background: AppColors.surface,
                          border: AppColors.border,
                          radius: Corners.full,
                          style: TypeScale.labelMd,
                          ink: AppColors.primary,
                          children: [TravelText("28 places")],
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  horizontal: true,
                  center: true,
                  middle: true,
                  stretch: true,
                  flex: [1],
                  children: [
                    TravelPanel(
                      gap: Space.xl,
                      center: true,
                      children: [
                        TravelPanel(
                          stretch: true,
                          padding: EdgeInsets.fromLTRB(
                            Space.lg,
                            Space.sm,
                            Space.lg,
                            Space.sm,
                          ),
                          background: AppColors.surface,
                          border: AppColors.border,
                          radius: Corners.full,
                          shadow: true,
                          style: TypeScale.labelMd,
                          ink: AppColors.primary,
                          children: [
                            TravelPanel(
                              style: TypeScale.labelMd,
                              children: [
                                TravelText("Kandy · 115 km from Colombo"),
                              ],
                            ),
                          ],
                        ),
                        TravelPanel(
                          horizontal: true,
                          gap: Space.xs,
                          center: true,
                          stretch: true,
                          padding: EdgeInsets.fromLTRB(
                            Space.lg,
                            Space.sm,
                            Space.lg,
                            Space.sm,
                          ),
                          background: AppColors.softAccent,
                          border: AppColors.aiAccent,
                          radius: Corners.full,
                          shadow: true,
                          style: TypeScale.labelLg,
                          ink: AppColors.onSoftAccent,
                          flex: [0, 1],
                          children: [
                            TravelIcon("location_on", size: 18),
                            TravelPanel(
                              style: TypeScale.labelLg,
                              children: [TravelText("Ella · Selected Stop")],
                            ),
                          ],
                        ),
                        TravelPanel(
                          stretch: true,
                          padding: EdgeInsets.fromLTRB(
                            Space.lg,
                            Space.sm,
                            Space.lg,
                            Space.sm,
                          ),
                          background: AppColors.surface,
                          border: AppColors.border,
                          radius: Corners.full,
                          shadow: true,
                          style: TypeScale.labelMd,
                          ink: AppColors.primary,
                          children: [
                            TravelPanel(
                              style: TypeScale.labelMd,
                              children: [
                                TravelText("Weligama · Southern Coast"),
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
                  gap: Space.lg,
                  center: true,
                  between: true,
                  stretch: true,
                  padding: EdgeInsets.all(Space.lg),
                  background: AppColors.surface,
                  border: AppColors.border,
                  radius: Corners.lg,
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      gap: Space.xs,
                      children: [
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.aiAccentText,
                          children: [
                            TravelText("96% Match for Hill Country & Coast"),
                          ],
                        ),
                        TravelPanel(
                          style: TypeScale.headlineSm,
                          ink: AppColors.primary,
                          heading: true,
                          children: [TravelText("Nine Arch Bridge · Demodara")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [
                            TravelText(
                              "Train crossing at 09:30 · Easy 20-min forest walk",
                            ),
                          ],
                        ),
                      ],
                    ),
                    TravelButton(
                      "k02",
                      control: 2,
                      group: 1,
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
                            children: [TravelText("Add to Trip Chat")],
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
                  group: 2,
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
                  group: 2,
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
                      TravelIcon("explore", size: 20, filled: true),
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
                  group: 2,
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
                  group: 2,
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
                  group: 2,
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
                  group: 3,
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
