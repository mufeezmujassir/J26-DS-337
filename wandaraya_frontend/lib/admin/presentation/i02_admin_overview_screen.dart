// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class I02AdminOverviewScreen extends StatelessWidget {
  const I02AdminOverviewScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "i02",
    body: TravelPanel(
      viewport: true,
      horizontal: true,
      stretch: true,
      background: AppColors.background,
      flex: [0, 2],
      children: [
        TravelPanel(
          between: true,
          width: 240,
          padding: EdgeInsets.all(Space.lg),
          background: AppColors.surface,
          border: AppColors.border,
          side: "r",
          children: [
            TravelPanel(
              gap: Space.lg,
              stretch: true,
              children: [
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  center: true,
                  stretch: true,
                  padding: EdgeInsets.fromLTRB(Space.sm, 0, Space.sm, 0),
                  flex: [0, 1],
                  children: [
                    TravelImage(
                      "brand/logo.png",
                      width: 32,
                      height: 32,
                      label: "WANDARAYA",
                    ),
                    TravelPanel(
                      children: [
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.primary,
                          children: [TravelText("WANDARAYA")],
                        ),
                        TravelPanel(
                          style: TypeScale.labelSm,
                          ink: AppColors.muted,
                          children: [TravelText("Research Console")],
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  children: [
                    TravelButton(
                      "i02",
                      control: -1,
                      group: 0,
                      selected: true,
                      child: TravelPanel(
                        horizontal: true,
                        gap: Space.sm,
                        center: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                        background: AppColors.softAccent,
                        border: Color(0x4d19A7A0),
                        radius: Corners.md,
                        style: TypeScale.labelMd,
                        ink: AppColors.onSoftAccent,
                        flex: [0, 1],
                        children: [
                          TravelIcon("dashboard", size: 18),
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Overview")],
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "i03",
                      control: -1,
                      group: 0,
                      child: TravelPanel(
                        horizontal: true,
                        gap: Space.sm,
                        center: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                        radius: Corners.md,
                        style: TypeScale.labelMd,
                        ink: AppColors.onSurface,
                        flex: [0, 1],
                        children: [
                          TravelIcon(
                            "place",
                            size: 18,
                            color: AppColors.secondary,
                          ),
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Destinations")],
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "i05",
                      control: -1,
                      group: 0,
                      child: TravelPanel(
                        horizontal: true,
                        gap: Space.sm,
                        center: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                        radius: Corners.md,
                        style: TypeScale.labelMd,
                        ink: AppColors.onSurface,
                        flex: [0, 1],
                        children: [
                          TravelIcon(
                            "database",
                            size: 18,
                            color: AppColors.secondary,
                          ),
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Data Sources")],
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "i06",
                      control: -1,
                      group: 0,
                      child: TravelPanel(
                        horizontal: true,
                        gap: Space.sm,
                        center: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                        radius: Corners.md,
                        style: TypeScale.labelMd,
                        ink: AppColors.onSurface,
                        flex: [0, 1],
                        children: [
                          TravelIcon(
                            "sync",
                            size: 18,
                            color: AppColors.secondary,
                          ),
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Ingestion")],
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "i11",
                      control: -1,
                      group: 0,
                      child: TravelPanel(
                        horizontal: true,
                        gap: Space.sm,
                        center: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                        radius: Corners.md,
                        style: TypeScale.labelMd,
                        ink: AppColors.onSurface,
                        flex: [0, 1],
                        children: [
                          TravelIcon(
                            "groups",
                            size: 18,
                            color: AppColors.secondary,
                          ),
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Group Research")],
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "directory",
                      control: -1,
                      group: 0,
                      child: TravelPanel(
                        horizontal: true,
                        gap: Space.sm,
                        center: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                        radius: Corners.md,
                        style: TypeScale.labelMd,
                        ink: AppColors.onSurface,
                        flex: [0, 1],
                        children: [
                          TravelIcon(
                            "hub",
                            size: 18,
                            color: AppColors.secondary,
                          ),
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Orchestration")],
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "i15",
                      control: -1,
                      group: 0,
                      child: TravelPanel(
                        horizontal: true,
                        gap: Space.sm,
                        center: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                        radius: Corners.md,
                        style: TypeScale.labelMd,
                        ink: AppColors.onSurface,
                        flex: [0, 1],
                        children: [
                          TravelIcon(
                            "analytics",
                            size: 18,
                            color: AppColors.secondary,
                          ),
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Evaluation")],
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "i19",
                      control: -1,
                      group: 0,
                      child: TravelPanel(
                        horizontal: true,
                        gap: Space.sm,
                        center: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                        radius: Corners.md,
                        style: TypeScale.labelMd,
                        ink: AppColors.onSurface,
                        flex: [0, 1],
                        children: [
                          TravelIcon(
                            "history",
                            size: 18,
                            color: AppColors.secondary,
                          ),
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Audit")],
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              horizontal: true,
              gap: Space.sm,
              center: true,
              between: true,
              stretch: true,
              padding: EdgeInsets.fromLTRB(0, Space.md, 0, 0),
              border: AppColors.border,
              side: "t",
              flex: [1, 1],
              children: [
                TravelPanel(
                  style: TypeScale.bodySm,
                  ink: AppColors.muted,
                  children: [TravelText("Dr. Amara Silva")],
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
                  style: TypeScale.labelSm,
                  ink: AppColors.onSoftAccent,
                  children: [TravelText("Admin")],
                ),
              ],
            ),
          ],
        ),
        TravelPanel(
          stretch: true,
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
              background: AppColors.surface,
              border: AppColors.border,
              side: "b",
              flex: [1, 1],
              children: [
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  center: true,
                  flex: [1, 1, 1],
                  children: [
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.muted,
                      children: [TravelText("Console")],
                    ),
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.muted,
                      children: [TravelText("/")],
                    ),
                    TravelPanel(
                      style: TypeScale.headlineSm,
                      ink: AppColors.primary,
                      heading: true,
                      children: [TravelText("System Overview")],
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
                  radius: Corners.full,
                  style: TypeScale.labelMd,
                  ink: AppColors.onSoftAccent,
                  children: [TravelText("Demo Metrics")],
                ),
              ],
            ),
            TravelPanel(
              gap: Space.xl,
              stretch: true,
              padding: EdgeInsets.all(Space.xl),
              children: [
                TravelPanel(
                  columns: 4,
                  gap: Space.lg,
                  stretch: true,
                  children: [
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
                          ink: AppColors.muted,
                          children: [TravelText("Dataset Freshness")],
                        ),
                        TravelPanel(
                          style: TypeScale.headlineLg,
                          ink: AppColors.primary,
                          heading: true,
                          children: [TravelText("98.4%")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.successText,
                          children: [TravelText("Synced 18m ago (Demo)")],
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
                          ink: AppColors.muted,
                          children: [TravelText("Service Health")],
                        ),
                        TravelPanel(
                          style: TypeScale.headlineLg,
                          ink: AppColors.successText,
                          heading: true,
                          children: [TravelText("Operational")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [TravelText("All 4 agent stages up")],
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
                          ink: AppColors.muted,
                          children: [TravelText("Pending Place Reviews")],
                        ),
                        TravelPanel(
                          style: TypeScale.headlineLg,
                          ink: AppColors.warningText,
                          heading: true,
                          children: [TravelText("14")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [TravelText("3 Poya schedule updates")],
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
                          ink: AppColors.muted,
                          children: [TravelText("Active Incidents")],
                        ),
                        TravelPanel(
                          style: TypeScale.headlineLg,
                          ink: AppColors.errorText,
                          heading: true,
                          children: [TravelText("1")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [TravelText("RDA road feed delay")],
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
                          style: TypeScale.headlineSm,
                          ink: AppColors.primary,
                          heading: true,
                          children: [
                            TravelText("Recent Incidents & Sync Checks"),
                          ],
                        ),
                        TravelButton(
                          "i19",
                          control: 0,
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
                                children: [TravelText("View audit log")],
                              ),
                            ],
                          ),
                        ),
                      ],
                    ),
                    TravelTable([
                      [
                        TravelPanel(
                          padding: EdgeInsets.fromLTRB(
                            Space.lg,
                            Space.md,
                            Space.lg,
                            Space.md,
                          ),
                          style: TypeScale.labelMd,
                          ink: AppColors.muted,
                          children: [TravelText("Source / Service")],
                        ),
                        TravelPanel(
                          padding: EdgeInsets.fromLTRB(
                            Space.lg,
                            Space.md,
                            Space.lg,
                            Space.md,
                          ),
                          style: TypeScale.labelMd,
                          ink: AppColors.muted,
                          children: [TravelText("Status")],
                        ),
                        TravelPanel(
                          padding: EdgeInsets.fromLTRB(
                            Space.lg,
                            Space.md,
                            Space.lg,
                            Space.md,
                          ),
                          style: TypeScale.labelMd,
                          ink: AppColors.muted,
                          children: [TravelText("Detail")],
                        ),
                        TravelPanel(
                          padding: EdgeInsets.fromLTRB(
                            Space.lg,
                            Space.md,
                            Space.lg,
                            Space.md,
                          ),
                          style: TypeScale.labelMd,
                          ink: AppColors.muted,
                          children: [TravelText("Updated")],
                        ),
                      ],
                      [
                        TravelPanel(
                          padding: EdgeInsets.fromLTRB(
                            Space.lg,
                            Space.md,
                            Space.lg,
                            Space.md,
                          ),
                          style: TypeScale.bodyMd,
                          ink: AppColors.onSurface,
                          children: [TravelText("RDA Highway Alerts")],
                        ),
                        TravelPanel(
                          padding: EdgeInsets.fromLTRB(
                            Space.lg,
                            Space.md,
                            Space.lg,
                            Space.md,
                          ),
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
                              children: [TravelText("Delayed")],
                            ),
                          ],
                        ),
                        TravelPanel(
                          padding: EdgeInsets.fromLTRB(
                            Space.lg,
                            Space.md,
                            Space.lg,
                            Space.md,
                          ),
                          style: TypeScale.bodyMd,
                          ink: AppColors.muted,
                          children: [
                            TravelText(
                              "Timeout on Badulla–Ella corridor feed (Demo)",
                            ),
                          ],
                        ),
                        TravelPanel(
                          padding: EdgeInsets.fromLTRB(
                            Space.lg,
                            Space.md,
                            Space.lg,
                            Space.md,
                          ),
                          style: TypeScale.bodyMd,
                          ink: AppColors.muted,
                          children: [TravelText("10:12 AM")],
                        ),
                      ],
                      [
                        TravelPanel(
                          padding: EdgeInsets.fromLTRB(
                            Space.lg,
                            Space.md,
                            Space.lg,
                            Space.md,
                          ),
                          style: TypeScale.bodyMd,
                          ink: AppColors.onSurface,
                          children: [TravelText("Met Dept Weather API")],
                        ),
                        TravelPanel(
                          padding: EdgeInsets.fromLTRB(
                            Space.lg,
                            Space.md,
                            Space.lg,
                            Space.md,
                          ),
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
                              style: TypeScale.labelMd,
                              ink: AppColors.successText,
                              children: [TravelText("Healthy")],
                            ),
                          ],
                        ),
                        TravelPanel(
                          padding: EdgeInsets.fromLTRB(
                            Space.lg,
                            Space.md,
                            Space.lg,
                            Space.md,
                          ),
                          style: TypeScale.bodyMd,
                          ink: AppColors.muted,
                          children: [TravelText("25 districts refreshed")],
                        ),
                        TravelPanel(
                          padding: EdgeInsets.fromLTRB(
                            Space.lg,
                            Space.md,
                            Space.lg,
                            Space.md,
                          ),
                          style: TypeScale.bodyMd,
                          ink: AppColors.muted,
                          children: [TravelText("09:40 AM")],
                        ),
                      ],
                    ]),
                  ],
                ),
              ],
            ),
          ],
        ),
      ],
    ),
  );
}
