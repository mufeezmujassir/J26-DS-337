// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class K27ConfirmedTripPinnedInChatScreen extends StatelessWidget {
  const K27ConfirmedTripPinnedInChatScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "k27",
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
              border: AppColors.success,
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
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      flex: [0, 1],
                      children: [
                        TravelIcon(
                          "verified",
                          size: 24,
                          color: AppColors.successText,
                        ),
                        TravelPanel(
                          children: [
                            TravelPanel(
                              style: TypeScale.headlineSm,
                              ink: AppColors.primary,
                              heading: true,
                              children: [TravelText("Trip Confirmed (v1.0)")],
                            ),
                            TravelPanel(
                              style: TypeScale.bodySm,
                              ink: AppColors.muted,
                              children: [
                                TravelText("10–14 Jan · Saved to Trips"),
                              ],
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
                      ink: AppColors.aiAccentText,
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
                      "k28",
                      control: 1,
                      group: 0,
                      selected: true,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        minHeight: Space.touchTarget,
                        background: AppColors.primary,
                        radius: Corners.md,
                        style: TypeScale.labelMd,
                        ink: AppColors.onPrimary,
                        children: [TravelText("Start trip")],
                      ),
                    ),
                    TravelButton(
                      "h02",
                      control: 2,
                      group: 0,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        minHeight: Space.touchTarget,
                        background: AppColors.surface,
                        border: AppColors.border,
                        radius: Corners.md,
                        style: TypeScale.labelMd,
                        ink: AppColors.primary,
                        children: [TravelText("View itinerary")],
                      ),
                    ),
                  ],
                ),
                TravelButton(
                  "l04",
                  control: 3,
                  group: 1,
                  selected: true,
                  child: TravelPanel(
                    center: true,
                    middle: true,
                    stretch: true,
                    minHeight: Space.touchTarget,
                    background: AppColors.softAccent,
                    radius: Corners.md,
                    style: TypeScale.labelMd,
                    ink: AppColors.onSoftAccent,
                    children: [TravelText("Share sanitized snapshot")],
                  ),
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
                      ink: AppColors.successText,
                      children: [TravelText("Trip confirmed · v1.0")],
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
              background: AppColors.successContainer,
              radius: Corners.full,
              style: TypeScale.labelMd,
              ink: AppColors.successText,
              children: [TravelText("Ready")],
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
          hint: "Message group or ask WANDARAYA…",
          initial: "",
          composer: true,
        ),
        TravelButton(
          "send",
          control: 4,
          group: 3,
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
