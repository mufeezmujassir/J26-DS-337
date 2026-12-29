// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class H01MyTripsScreen extends StatelessWidget {
  const H01MyTripsScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "h01",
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
            TravelPanel(
              stretch: true,
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              shadow: true,
              article: true,
              children: [
                TravelPanel(
                  stretch: true,
                  children: [
                    TravelImage(
                      "images/onboarding_tea_country.png",
                      height: 144,
                      label: "Hill Country & Coast",
                    ),
                    TravelPanel(
                      overlay: Alignment.topRight,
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
                      children: [TravelText("Confirmed · v1.1")],
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.sm,
                  stretch: true,
                  padding: EdgeInsets.all(Space.md),
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      between: true,
                      stretch: true,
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
                              ink: AppColors.muted,
                              children: [
                                TravelText(
                                  "10–14 Jan · 3 travelers · LKR 114,300 est.",
                                ),
                              ],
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
                          radius: Corners.full,
                          style: TypeScale.labelMd,
                          ink: AppColors.onSoftAccent,
                          children: [TravelText("Monitoring ON")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      columns: 2,
                      gap: Space.sm,
                      stretch: true,
                      children: [
                        TravelButton(
                          "h02",
                          control: 5,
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
                                children: [TravelText("Open trip")],
                              ),
                            ],
                          ),
                        ),
                        TravelButton(
                          "k27",
                          control: 6,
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
                            background: AppColors.softAccent,
                            radius: Corners.md,
                            style: TypeScale.labelMd,
                            ink: AppColors.onSoftAccent,
                            children: [
                              TravelPanel(
                                style: TypeScale.labelMd,
                                children: [TravelText("Open chat")],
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
            TravelPanel(
              horizontal: true,
              gap: Space.md,
              center: true,
              between: true,
              stretch: true,
              padding: EdgeInsets.all(Space.md),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              flex: [2, 0],
              article: true,
              children: [
                TravelPanel(
                  gap: Space.xs,
                  children: [
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.warningText,
                      children: [TravelText("Draft · Places shortlisted")],
                    ),
                    TravelPanel(
                      style: TypeScale.labelLg,
                      ink: AppColors.primary,
                      heading: true,
                      children: [TravelText("Jaffna & Northern Islands")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.muted,
                      children: [TravelText("Edited yesterday")],
                    ),
                  ],
                ),
                TravelButton(
                  "h16",
                  control: 7,
                  group: 1,
                  child: TravelPanel(
                    center: true,
                    middle: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                    background: AppColors.surface,
                    border: AppColors.border,
                    radius: Corners.md,
                    style: TypeScale.labelMd,
                    ink: AppColors.primary,
                    children: [
                      TravelPanel(
                        style: TypeScale.labelMd,
                        children: [TravelText("Resume")],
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
              children: [TravelText("My Trips")],
            ),
            TravelButton(
              "k02",
              control: 0,
              group: 2,
              selected: true,
              child: TravelPanel(
                horizontal: true,
                gap: Space.xs,
                center: true,
                minHeight: Space.touchTarget,
                padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                background: AppColors.primary,
                radius: Corners.full,
                style: TypeScale.labelMd,
                ink: AppColors.onPrimary,
                flex: [0, 1],
                children: [
                  TravelIcon("add", size: 18),
                  TravelPanel(
                    style: TypeScale.labelMd,
                    children: [TravelText("New trip")],
                  ),
                ],
              ),
            ),
          ],
        ),
        TravelPanel(
          columns: 4,
          gap: Space.xs,
          stretch: true,
          padding: EdgeInsets.all(Space.xs),
          background: AppColors.background,
          border: AppColors.border,
          radius: Corners.md,
          children: [
            TravelButton(
              "pick",
              control: 1,
              group: 3,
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
                    children: [TravelText("Upcoming")],
                  ),
                ],
              ),
            ),
            TravelButton(
              "pick",
              control: 2,
              group: 3,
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
                    children: [TravelText("Active")],
                  ),
                ],
              ),
            ),
            TravelButton(
              "h16",
              control: 3,
              group: 3,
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
                    children: [TravelText("Drafts")],
                  ),
                ],
              ),
            ),
            TravelButton(
              "h03",
              control: 4,
              group: 3,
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
                    children: [TravelText("Past")],
                  ),
                ],
              ),
            ),
          ],
        ),
      ],
    ),
    footer: TravelTabs("h01"),
  );
}
