// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class K08PinnedEditableTripBriefScreen extends StatelessWidget {
  const K08PinnedEditableTripBriefScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "k08",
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
              border: AppColors.primary,
              radius: Corners.lg,
              shadow: true,
              article: true,
              children: [
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  center: true,
                  between: true,
                  stretch: true,
                  padding: EdgeInsets.fromLTRB(0, 0, 0, Space.sm),
                  border: AppColors.border,
                  side: "b",
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.xs,
                      center: true,
                      flex: [0, 1],
                      children: [
                        TravelIcon(
                          "push_pin",
                          size: 20,
                          color: AppColors.primary,
                        ),
                        TravelPanel(
                          style: TypeScale.headlineSm,
                          ink: AppColors.primary,
                          heading: true,
                          children: [TravelText("Trip Brief v1")],
                        ),
                      ],
                    ),
                    TravelButton(
                      "edit",
                      control: 1,
                      group: 0,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        style: TypeScale.labelMd,
                        ink: AppColors.secondary,
                        children: [TravelText("Edit brief")],
                      ),
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.sm,
                  stretch: true,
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
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [TravelText("Origin & Dates")],
                        ),
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.onSurface,
                          children: [
                            TravelText("Colombo · 10–14 Jan (5 days)"),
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
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [TravelText("Travelers")],
                        ),
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.onSurface,
                          children: [TravelText("3 friends · Relaxed pace")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      between: true,
                      stretch: true,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [TravelText("Budget (Total)")],
                        ),
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.onSurface,
                          children: [TravelText("LKR 120,000")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      between: true,
                      stretch: true,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [TravelText("Transport & Limits")],
                        ),
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.onSurface,
                          children: [
                            TravelText("Scenic train · No long hikes"),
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
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [TravelText("Accessibility")],
                        ),
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.warningText,
                          children: [TravelText("Unknown (optional)")],
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  stretch: true,
                  padding: EdgeInsets.all(Space.sm),
                  background: AppColors.background,
                  border: AppColors.border,
                  radius: Corners.md,
                  children: [
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.muted,
                      children: [
                        TravelText(
                          "Source: Nadeesha (dates, origin), Kasun (train, no hikes), Dinithi (relaxed vibe).",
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
                  padding: EdgeInsets.fromLTRB(0, Space.xs, 0, 0),
                  flex: [2],
                  children: [
                    TravelButton(
                      "k09",
                      control: 2,
                      group: 1,
                      selected: true,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        stretch: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(
                          Space.lg,
                          Space.sm,
                          Space.lg,
                          Space.sm,
                        ),
                        background: AppColors.primary,
                        radius: Corners.md,
                        ink: AppColors.onPrimary,
                        children: [
                          TravelPanel(
                            style: TypeScale.labelLg,
                            children: [TravelText("Confirm & find places")],
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              center: true,
              stretch: true,
              children: [
                TravelPanel(
                  style: TypeScale.bodySm,
                  ink: AppColors.muted,
                  children: [
                    TravelText("Waiting for group confirmation (2/3 approved)"),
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
                  group: 2,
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
                      children: [TravelText("Hill Country & Coast")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.muted,
                      children: [TravelText("3 members · Confirm brief")],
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
              ink: AppColors.primary,
              children: [TravelText("Pinned")],
            ),
          ],
        ),
        TravelPanel(
          rail: true,
          gap: Space.xs,
          center: true,
          stretch: true,
          padding: EdgeInsets.fromLTRB(
            Space.pageMargin,
            Space.xs,
            Space.pageMargin,
            Space.xs,
          ),
          background: AppColors.surfaceVariant,
          border: AppColors.border,
          side: "t",
          children: [
            TravelButton(
              "k08",
              control: -1,
              group: 3,
              selected: true,
              child: TravelPanel(
                padding: EdgeInsets.fromLTRB(
                  Space.sm,
                  Space.xs,
                  Space.sm,
                  Space.xs,
                ),
                background: AppColors.primary,
                radius: Corners.full,
                style: TypeScale.labelMd,
                ink: AppColors.onPrimary,
                children: [TravelText("1. Brief")],
              ),
            ),
            TravelIcon("chevron_right", size: 14, color: AppColors.muted),
            TravelButton(
              "k11",
              control: -1,
              group: 3,
              child: TravelPanel(
                padding: EdgeInsets.fromLTRB(
                  Space.sm,
                  Space.xs,
                  Space.sm,
                  Space.xs,
                ),
                radius: Corners.full,
                style: TypeScale.labelMd,
                ink: AppColors.muted,
                children: [TravelText("2. Places")],
              ),
            ),
            TravelIcon("chevron_right", size: 14, color: AppColors.muted),
            TravelButton(
              "k16",
              control: -1,
              group: 3,
              child: TravelPanel(
                padding: EdgeInsets.fromLTRB(
                  Space.sm,
                  Space.xs,
                  Space.sm,
                  Space.xs,
                ),
                radius: Corners.full,
                style: TypeScale.labelMd,
                ink: AppColors.muted,
                children: [TravelText("3. Route")],
              ),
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
          hint: "Suggest a correction to the brief…",
          initial: "",
          composer: true,
        ),
        TravelButton(
          "send",
          control: 3,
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
