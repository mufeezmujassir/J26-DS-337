// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class I17ConsentAdministrationScreen extends StatelessWidget {
  const I17ConsentAdministrationScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "i17",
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
                            "dashboard",
                            size: 18,
                            color: AppColors.secondary,
                          ),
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
                      "i16",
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
                            "manage_accounts",
                            size: 18,
                            color: AppColors.secondary,
                          ),
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Users")],
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "i16",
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
                          TravelIcon("verified_user", size: 18),
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Consent Admin")],
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "i18",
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
                            "flag",
                            size: 18,
                            color: AppColors.secondary,
                          ),
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Feedback")],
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
                      children: [TravelText("Consent Administration")],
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
                  children: [TravelText("Active Policy: v2.1")],
                ),
              ],
            ),
            TravelPanel(
              gap: Space.lg,
              stretch: true,
              padding: EdgeInsets.all(Space.xl),
              children: [
                TravelPanel(
                  columns: 3,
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
                          children: [TravelText("Research Opt-In")],
                        ),
                        TravelPanel(
                          style: TypeScale.headlineLg,
                          ink: AppColors.primary,
                          heading: true,
                          children: [TravelText("64.2%")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [TravelText("Demo aggregate")],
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
                          children: [TravelText("Emotion Analysis Opt-In")],
                        ),
                        TravelPanel(
                          style: TypeScale.headlineLg,
                          ink: AppColors.primary,
                          heading: true,
                          children: [TravelText("58.9%")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [TravelText("Demo aggregate")],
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
                          children: [TravelText("Pending Withdrawals")],
                        ),
                        TravelPanel(
                          style: TypeScale.headlineLg,
                          ink: AppColors.successText,
                          heading: true,
                          children: [TravelText("0")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [TravelText("Processed automatically")],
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
  );
}
