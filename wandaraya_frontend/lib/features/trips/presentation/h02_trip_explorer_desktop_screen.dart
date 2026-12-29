// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class H02TripExplorerDesktopScreen extends StatelessWidget {
  const H02TripExplorerDesktopScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "h02d",
    body: TravelPanel(
      viewport: true,
      stretch: true,
      background: AppColors.background,
      children: [
        TravelPanel(
          gap: Space.xl,
          stretch: true,
          padding: EdgeInsets.fromLTRB(
            Space.xxl,
            Space.xl,
            Space.xxl,
            Space.xl,
          ),
          children: [
            TravelPanel(
              horizontal: true,
              gap: Space.lg,
              center: true,
              between: true,
              stretch: true,
              padding: EdgeInsets.all(Space.xl),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.xl,
              flex: [1, 1],
              children: [
                TravelPanel(
                  gap: Space.xs,
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      stretch: true,
                      flex: [1, 1],
                      children: [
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
                          children: [TravelText("Confirmed · Plan v1.1")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [TravelText("10–14 Jan 2026 · 3 Friends")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      style: TypeScale.headlineLg,
                      ink: AppColors.primary,
                      heading: true,
                      children: [TravelText("Hill Country & Coast Explorer")],
                    ),
                  ],
                ),
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  center: true,
                  flex: [1, 1],
                  children: [
                    TravelButton(
                      "l04",
                      control: 1,
                      group: 0,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.lg, 0, Space.lg, 0),
                        background: AppColors.surface,
                        border: AppColors.border,
                        radius: Corners.md,
                        style: TypeScale.labelLg,
                        ink: AppColors.primary,
                        children: [
                          TravelPanel(
                            style: TypeScale.labelLg,
                            children: [TravelText("Publish sanitized plan")],
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "k08",
                      control: 2,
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
                            children: [TravelText("Edit in chat")],
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              columns: 12,
              gap: Space.lg,
              stretch: true,
              spans: [7, 5],
              children: [
                TravelPanel(
                  gap: Space.md,
                  stretch: true,
                  children: [
                    TravelPanel(
                      style: TypeScale.headlineMd,
                      ink: AppColors.primary,
                      heading: true,
                      children: [TravelText("Day-by-Day Itinerary")],
                    ),
                    TravelPanel(
                      gap: Space.xs,
                      stretch: true,
                      padding: EdgeInsets.all(Space.lg),
                      background: AppColors.surface,
                      border: AppColors.border,
                      radius: Corners.lg,
                      article: true,
                      children: [
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.aiAccentText,
                          children: [TravelText("Day 1 · Sat 10 Jan · Kandy")],
                        ),
                        TravelPanel(
                          style: TypeScale.headlineSm,
                          ink: AppColors.primary,
                          heading: true,
                          children: [
                            TravelText("Temple of the Tooth & Kandy Lake"),
                          ],
                        ),
                        TravelPanel(
                          style: TypeScale.bodyMd,
                          ink: AppColors.onSurfaceVariant,
                          children: [
                            TravelText(
                              "Morning arrival from Colombo, evening cultural walk, overnight at Kandy Hills Veranda.",
                            ),
                          ],
                        ),
                      ],
                    ),
                    TravelPanel(
                      gap: Space.xs,
                      stretch: true,
                      padding: EdgeInsets.all(Space.lg),
                      background: AppColors.surface,
                      border: AppColors.border,
                      radius: Corners.lg,
                      article: true,
                      children: [
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.aiAccentText,
                          children: [TravelText("Days 2–3 · 11–12 Jan · Ella")],
                        ),
                        TravelPanel(
                          style: TypeScale.headlineSm,
                          ink: AppColors.primary,
                          heading: true,
                          children: [
                            TravelText("Scenic Hill Train & Nine Arch Bridge"),
                          ],
                        ),
                        TravelPanel(
                          style: TypeScale.bodyMd,
                          ink: AppColors.onSurfaceVariant,
                          children: [
                            TravelText(
                              "11:10 Kandy–Ella train, sunrise ridge walk, and Uva Halpewatte Tea Factory indoor backup.",
                            ),
                          ],
                        ),
                      ],
                    ),
                    TravelPanel(
                      gap: Space.xs,
                      stretch: true,
                      padding: EdgeInsets.all(Space.lg),
                      background: AppColors.surface,
                      border: AppColors.border,
                      radius: Corners.lg,
                      article: true,
                      children: [
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.aiAccentText,
                          children: [
                            TravelText(
                              "Day 4 · Tue 13 Jan · Weligama (Duruthu Poya)",
                            ),
                          ],
                        ),
                        TravelPanel(
                          style: TypeScale.headlineSm,
                          ink: AppColors.primary,
                          heading: true,
                          children: [
                            TravelText("Coastal Transfer & Sunset Beach"),
                          ],
                        ),
                        TravelPanel(
                          style: TypeScale.bodyMd,
                          ink: AppColors.onSurfaceVariant,
                          children: [
                            TravelText(
                              "Private van to Weligama with Poya holiday schedule buffer; overnight at Friend's Villa.",
                            ),
                          ],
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
                      gap: Space.sm,
                      stretch: true,
                      padding: EdgeInsets.all(Space.lg),
                      background: AppColors.surface,
                      border: AppColors.border,
                      radius: Corners.lg,
                      children: [
                        TravelPanel(
                          style: TypeScale.headlineSm,
                          ink: AppColors.primary,
                          heading: true,
                          children: [TravelText("Confirmed Stays")],
                        ),
                        TravelPanel(
                          stretch: true,
                          children: [
                            TravelPanel(
                              horizontal: true,
                              center: true,
                              between: true,
                              stretch: true,
                              padding: EdgeInsets.fromLTRB(
                                0,
                                Space.sm,
                                0,
                                Space.sm,
                              ),
                              flex: [1, 1],
                              children: [
                                TravelPanel(
                                  style: TypeScale.bodyMd,
                                  ink: AppColors.onSurface,
                                  children: [TravelText("Kandy Hills Veranda")],
                                ),
                                TravelPanel(
                                  style: TypeScale.labelMd,
                                  ink: AppColors.muted,
                                  children: [TravelText("Night 1")],
                                ),
                              ],
                            ),
                            TravelPanel(
                              horizontal: true,
                              center: true,
                              between: true,
                              stretch: true,
                              padding: EdgeInsets.fromLTRB(
                                0,
                                Space.sm,
                                0,
                                Space.sm,
                              ),
                              flex: [1, 1],
                              children: [
                                TravelPanel(
                                  style: TypeScale.bodyMd,
                                  ink: AppColors.onSurface,
                                  children: [TravelText("Misty Tea Cottage")],
                                ),
                                TravelPanel(
                                  style: TypeScale.labelMd,
                                  ink: AppColors.muted,
                                  children: [TravelText("Nights 2–3")],
                                ),
                              ],
                            ),
                            TravelPanel(
                              horizontal: true,
                              center: true,
                              between: true,
                              stretch: true,
                              padding: EdgeInsets.fromLTRB(
                                0,
                                Space.sm,
                                0,
                                Space.sm,
                              ),
                              flex: [1, 1],
                              children: [
                                TravelPanel(
                                  style: TypeScale.bodyMd,
                                  ink: AppColors.onSurface,
                                  children: [TravelText("Friend's Villa")],
                                ),
                                TravelPanel(
                                  style: TypeScale.labelMd,
                                  ink: AppColors.muted,
                                  children: [TravelText("Night 4")],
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
                      padding: EdgeInsets.all(Space.lg),
                      background: AppColors.surface,
                      border: AppColors.border,
                      radius: Corners.lg,
                      children: [
                        TravelPanel(
                          style: TypeScale.headlineSm,
                          ink: AppColors.primary,
                          heading: true,
                          children: [TravelText("Estimated Budget")],
                        ),
                        TravelPanel(
                          horizontal: true,
                          between: true,
                          stretch: true,
                          flex: [1, 1],
                          children: [
                            TravelPanel(
                              style: TypeScale.bodyMd,
                              ink: AppColors.muted,
                              children: [TravelText("Total (3 Travelers)")],
                            ),
                            TravelPanel(
                              style: TypeScale.headlineMd,
                              ink: AppColors.primary,
                              heading: true,
                              children: [TravelText("LKR 114,300")],
                            ),
                          ],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [
                            TravelText(
                              "Informational estimate only · No live bookings processed.",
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
                  group: 1,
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
                  group: 1,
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
                  group: 1,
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
                  group: 1,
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
                      TravelIcon("luggage", size: 20, filled: true),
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
                  group: 1,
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
                  group: 2,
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
