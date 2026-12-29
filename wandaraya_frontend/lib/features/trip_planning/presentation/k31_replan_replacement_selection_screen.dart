// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class K31ReplanReplacementSelectionScreen extends StatelessWidget {
  const K31ReplanReplacementSelectionScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "k31",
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
              gap: Space.sm,
              stretch: true,
              padding: EdgeInsets.all(Space.lg),
              background: AppColors.surface,
              border: AppColors.aiAccent,
              radius: Corners.lg,
              shadow: true,
              article: true,
              children: [
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  between: true,
                  stretch: true,
                  flex: [1, 0],
                  children: [
                    TravelPanel(
                      children: [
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
                          children: [TravelText("Recommended · 2 votes")],
                        ),
                        TravelPanel(
                          margin: EdgeInsets.fromLTRB(0, Space.sm, 0, 0),
                          style: TypeScale.headlineSm,
                          ink: AppColors.primary,
                          heading: true,
                          children: [
                            TravelText("Halpewatte Tea Factory & Tasting"),
                          ],
                        ),
                      ],
                    ),
                    TravelIcon(
                      "check_circle",
                      size: 24,
                      color: AppColors.aiAccentText,
                      filled: true,
                    ),
                  ],
                ),
                TravelPanel(
                  style: TypeScale.bodyMd,
                  ink: AppColors.muted,
                  children: [
                    TravelText(
                      "Covered heritage tea processing tour with warm Ceylon tea tasting, 12 min from Misty Tea Cottage.",
                    ),
                  ],
                ),
                TravelPanel(
                  horizontal: true,
                  center: true,
                  between: true,
                  stretch: true,
                  padding: EdgeInsets.fromLTRB(0, Space.xs, 0, 0),
                  border: AppColors.border,
                  side: "t",
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.onSurface,
                      children: [TravelText("+LKR 1,800 / group")],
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
                        padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                        background: AppColors.softAccent,
                        radius: Corners.md,
                        style: TypeScale.labelMd,
                        ink: AppColors.onSoftAccent,
                        children: [
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Selected")],
                          ),
                        ],
                      ),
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
              shadow: true,
              article: true,
              children: [
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  between: true,
                  stretch: true,
                  flex: [1],
                  children: [
                    TravelPanel(
                      children: [
                        TravelPanel(
                          padding: EdgeInsets.fromLTRB(
                            Space.sm,
                            Space.xs,
                            Space.sm,
                            Space.xs,
                          ),
                          background: AppColors.surfaceVariant,
                          radius: Corners.full,
                          style: TypeScale.labelMd,
                          ink: AppColors.onSurfaceVariant,
                          children: [TravelText("Covered · 1 vote")],
                        ),
                        TravelPanel(
                          margin: EdgeInsets.fromLTRB(0, Space.sm, 0, 0),
                          style: TypeScale.headlineSm,
                          ink: AppColors.primary,
                          heading: true,
                          children: [
                            TravelText("Ella Spice Garden Cooking Class"),
                          ],
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  style: TypeScale.bodyMd,
                  ink: AppColors.muted,
                  children: [
                    TravelText(
                      "Hands-on Sri Lankan curry & sambol workshop under a sheltered veranda, 8 min from town.",
                    ),
                  ],
                ),
                TravelPanel(
                  horizontal: true,
                  center: true,
                  between: true,
                  stretch: true,
                  padding: EdgeInsets.fromLTRB(0, Space.xs, 0, 0),
                  border: AppColors.border,
                  side: "t",
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.onSurface,
                      children: [TravelText("+LKR 4,500 / group")],
                    ),
                    TravelButton(
                      "toggle",
                      control: 2,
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
                            children: [TravelText("Vote option")],
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ],
            ),
            TravelButton(
              "k32",
              control: 3,
              group: 2,
              selected: true,
              child: TravelPanel(
                horizontal: true,
                gap: Space.xs,
                center: true,
                middle: true,
                stretch: true,
                minHeight: Space.touchTarget,
                padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                background: AppColors.primary,
                radius: Corners.md,
                style: TypeScale.labelLg,
                ink: AppColors.onPrimary,
                flex: [0, 1],
                children: [
                  TravelIcon("alt_route", size: 18),
                  TravelPanel(
                    style: TypeScale.labelLg,
                    children: [TravelText("Confirm & re-check route")],
                  ),
                ],
              ),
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
                  group: 3,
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
                      children: [TravelText("Day 3 Replacements")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.aiAccentText,
                      children: [TravelText("Select 1 indoor option in Ella")],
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
              children: [TravelText("Demo")],
            ),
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
          hint: "Ask for another indoor place…",
          initial: "",
          composer: true,
        ),
        TravelButton(
          "send",
          control: 4,
          group: 4,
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
