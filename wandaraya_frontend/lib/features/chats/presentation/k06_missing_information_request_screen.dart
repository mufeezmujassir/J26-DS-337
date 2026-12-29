// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class K06MissingInformationRequestScreen extends StatelessWidget {
  const K06MissingInformationRequestScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "k06",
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
              background: AppColors.softAccent,
              border: Color(0x6619A7A0),
              radius: Corners.lg,
              article: true,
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
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      flex: [0, 1],
                      children: [
                        TravelImage(
                          "brand/logo.png",
                          width: 28,
                          height: 28,
                          label: "WANDARAYA",
                        ),
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.primary,
                          children: [TravelText("Quick question (1 of 2)")],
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
                      background: AppColors.warningContainer,
                      radius: Corners.full,
                      style: TypeScale.labelMd,
                      ink: AppColors.warningText,
                      children: [TravelText("Required")],
                    ),
                  ],
                ),
                TravelPanel(
                  style: TypeScale.bodyMd,
                  ink: AppColors.onSurface,
                  children: [
                    TravelText(
                      "What dates are you traveling, and where will you start from?",
                    ),
                  ],
                ),
                TravelPanel(
                  wrap: true,
                  gap: Space.xs,
                  stretch: true,
                  children: [
                    TravelPanel(
                      padding: EdgeInsets.fromLTRB(
                        Space.sm,
                        Space.xs,
                        Space.sm,
                        Space.xs,
                      ),
                      background: AppColors.surface,
                      border: AppColors.border,
                      radius: Corners.full,
                      style: TypeScale.labelMd,
                      ink: AppColors.primary,
                      children: [TravelText("Dates · Missing")],
                    ),
                    TravelPanel(
                      padding: EdgeInsets.fromLTRB(
                        Space.sm,
                        Space.xs,
                        Space.sm,
                        Space.xs,
                      ),
                      background: AppColors.surface,
                      border: AppColors.border,
                      radius: Corners.full,
                      style: TypeScale.labelMd,
                      ink: AppColors.primary,
                      children: [TravelText("Origin · Missing")],
                    ),
                    TravelPanel(
                      padding: EdgeInsets.fromLTRB(
                        Space.sm,
                        Space.xs,
                        Space.sm,
                        Space.xs,
                      ),
                      background: AppColors.surface,
                      border: AppColors.border,
                      radius: Corners.full,
                      style: TypeScale.labelMd,
                      ink: AppColors.muted,
                      children: [TravelText("Transport · Optional")],
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  padding: EdgeInsets.fromLTRB(0, Space.xs, 0, 0),
                  border: Color(0x3319A7A0),
                  side: "t",
                  children: [
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.onSoftAccent,
                      children: [
                        TravelText("Quick replies (or type in chat):"),
                      ],
                    ),
                    TravelPanel(
                      wrap: true,
                      gap: Space.sm,
                      stretch: true,
                      children: [
                        TravelButton(
                          "k07",
                          control: 2,
                          group: 0,
                          child: TravelPanel(
                            center: true,
                            middle: true,
                            minHeight: Space.touchTarget,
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
                            children: [TravelText("Colombo · 10–14 Jan")],
                          ),
                        ),
                        TravelButton(
                          "k07",
                          control: 3,
                          group: 0,
                          child: TravelPanel(
                            center: true,
                            middle: true,
                            minHeight: Space.touchTarget,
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
                            children: [TravelText("Kandy · 5 days flexible")],
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              gap: Space.xs,
              stretch: true,
              children: [
                TravelPanel(
                  stretch: true,
                  padding: EdgeInsets.fromLTRB(
                    Space.md,
                    Space.sm,
                    Space.md,
                    Space.sm,
                  ),
                  background: AppColors.primary,
                  radius: Corners.lg,
                  ink: AppColors.onPrimary,
                  children: [
                    TravelPanel(
                      style: TypeScale.bodyMd,
                      children: [TravelText("From Colombo, 10–14 January.")],
                    ),
                  ],
                ),
                TravelPanel(
                  style: TypeScale.bodySm,
                  ink: AppColors.muted,
                  children: [TravelText("You · 10:19 AM")],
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
                      children: [TravelText("Hill Country & Coast")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.aiAccentText,
                      children: [TravelText("Waiting for details")],
                    ),
                  ],
                ),
              ],
            ),
            TravelButton(
              "k37",
              control: 1,
              group: 2,
              label: "Chat options",
              child: TravelPanel(
                horizontal: true,
                center: true,
                middle: true,
                width: Space.touchTarget,
                minHeight: Space.touchTarget,
                radius: Corners.full,
                ink: AppColors.onSurface,
                flex: [0],
                children: [TravelIcon("more_vert", size: 20)],
              ),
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
          hint: "Type dates, origin, or tap a quick reply…",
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
