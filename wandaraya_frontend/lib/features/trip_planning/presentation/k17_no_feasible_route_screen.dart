// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class K17NoFeasibleRouteScreen extends StatelessWidget {
  const K17NoFeasibleRouteScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "k17",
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
          messages: true,
          children: [
            TravelPanel(
              gap: Space.md,
              stretch: true,
              padding: EdgeInsets.all(Space.lg),
              background: AppColors.surface,
              border: AppColors.error,
              radius: Corners.lg,
              article: true,
              children: [
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  stretch: true,
                  flex: [0, 1],
                  children: [
                    TravelPanel(
                      horizontal: true,
                      center: true,
                      middle: true,
                      width: 40,
                      minHeight: 40,
                      background: AppColors.errorContainer,
                      radius: Corners.full,
                      ink: AppColors.errorText,
                      flex: [0],
                      children: [TravelIcon("route", size: 22)],
                    ),
                    TravelPanel(
                      gap: Space.xs,
                      children: [
                        TravelPanel(
                          style: TypeScale.headlineSm,
                          ink: AppColors.errorText,
                          heading: true,
                          children: [
                            TravelText("Selected stops don’t fit in 3 days"),
                          ],
                        ),
                        TravelPanel(
                          style: TypeScale.bodyMd,
                          ink: AppColors.onSurface,
                          children: [
                            TravelText(
                              "Visiting Kandy, Ella, Trincomalee, and Galle in 3 days requires ~21 hours of transit. No stop was removed automatically.",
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
                  padding: EdgeInsets.fromLTRB(0, Space.xs, 0, 0),
                  border: AppColors.border,
                  side: "t",
                  children: [
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.onSurface,
                      children: [TravelText("Choose how to resolve:")],
                    ),
                    TravelButton(
                      "k15",
                      control: 1,
                      group: 0,
                      selected: true,
                      child: TravelPanel(
                        horizontal: true,
                        gap: Space.sm,
                        center: true,
                        between: true,
                        stretch: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.all(Space.md),
                        background: AppColors.softAccent,
                        border: AppColors.aiAccent,
                        radius: Corners.md,
                        flex: [1, 1],
                        children: [
                          TravelPanel(
                            children: [
                              TravelPanel(
                                style: TypeScale.labelLg,
                                ink: AppColors.primary,
                                children: [TravelText("Extend trip to 5 days")],
                              ),
                              TravelPanel(
                                style: TypeScale.bodySm,
                                ink: AppColors.onSoftAccent,
                                children: [
                                  TravelText(
                                    "Keeps all 4 selected places at a relaxed pace",
                                  ),
                                ],
                              ),
                            ],
                          ),
                          TravelPanel(
                            style: TypeScale.labelMd,
                            ink: AppColors.primary,
                            children: [TravelText("Apply")],
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "k15",
                      control: 2,
                      group: 0,
                      child: TravelPanel(
                        horizontal: true,
                        gap: Space.sm,
                        center: true,
                        between: true,
                        stretch: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.all(Space.md),
                        background: AppColors.background,
                        border: AppColors.border,
                        radius: Corners.md,
                        flex: [1, 1],
                        children: [
                          TravelPanel(
                            children: [
                              TravelPanel(
                                style: TypeScale.labelLg,
                                ink: AppColors.onSurface,
                                children: [TravelText("Remove Trincomalee")],
                              ),
                              TravelPanel(
                                style: TypeScale.bodySm,
                                ink: AppColors.muted,
                                children: [
                                  TravelText(
                                    "Fits Kandy, Ella & Galle into 3 days",
                                  ),
                                ],
                              ),
                            ],
                          ),
                          TravelPanel(
                            style: TypeScale.labelMd,
                            ink: AppColors.secondary,
                            children: [TravelText("Choose")],
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "k15",
                      control: 3,
                      group: 0,
                      child: TravelPanel(
                        horizontal: true,
                        gap: Space.sm,
                        center: true,
                        between: true,
                        stretch: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.all(Space.md),
                        background: AppColors.background,
                        border: AppColors.border,
                        radius: Corners.md,
                        flex: [1, 1],
                        children: [
                          TravelPanel(
                            children: [
                              TravelPanel(
                                style: TypeScale.labelLg,
                                ink: AppColors.onSurface,
                                children: [
                                  TravelText("Increase daily travel pace"),
                                ],
                              ),
                              TravelPanel(
                                style: TypeScale.bodySm,
                                ink: AppColors.muted,
                                children: [
                                  TravelText("Allows longer driving days"),
                                ],
                              ),
                            ],
                          ),
                          TravelPanel(
                            style: TypeScale.labelMd,
                            ink: AppColors.secondary,
                            children: [TravelText("Choose")],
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
          padding: EdgeInsets.fromLTRB(
            Space.pageMargin,
            Space.sm,
            Space.pageMargin,
            Space.sm,
          ),
          flex: [2, 0],
          children: [
            TravelPanel(
              horizontal: true,
              gap: Space.sm,
              center: true,
              flex: [0, 2],
              children: [
                TravelButton(
                  "k01",
                  control: 0,
                  group: 1,
                  label: "Back to Chats",
                  child: TravelPanel(
                    horizontal: true,
                    center: true,
                    middle: true,
                    width: Space.touchTarget,
                    minHeight: Space.touchTarget,
                    radius: Corners.full,
                    ink: AppColors.onSurface,
                    flex: [0],
                    children: [TravelIcon("arrow_back", size: 22)],
                  ),
                ),
                TravelPanel(
                  children: [
                    TravelPanel(
                      style: TypeScale.headlineSm,
                      ink: AppColors.primary,
                      heading: true,
                      children: [TravelText("Route Conflict")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.errorText,
                      children: [TravelText("Action needed before routing")],
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(width: Space.touchTarget, children: []),
          ],
        ),
      ],
    ),
    footer: TravelPanel(
      horizontal: true,
      gap: Space.sm,
      center: true,
      stretch: true,
      padding: EdgeInsets.fromLTRB(
        Space.pageMargin,
        Space.sm,
        Space.pageMargin,
        Space.sm,
      ),
      background: AppColors.surface,
      border: AppColors.border,
      side: "t",
      flex: [2, 0],
      children: [
        TravelField(
          kind: "text",
          hint: "Tell your group what to adjust…",
          initial: "",
          composer: true,
        ),
        TravelButton(
          "send",
          control: 4,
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
  );
}
