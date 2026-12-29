// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class L05ShareLinkPreviewScreen extends StatelessWidget {
  const L05ShareLinkPreviewScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "l05",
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
              horizontal: true,
              gap: Space.sm,
              stretch: true,
              padding: EdgeInsets.all(Space.md),
              background: AppColors.softAccent,
              border: Color(0x6619A7A0),
              radius: Corners.lg,
              flex: [0, 1],
              children: [
                TravelIcon(
                  "verified_user",
                  size: 20,
                  color: AppColors.aiAccentText,
                ),
                TravelPanel(
                  style: TypeScale.bodySm,
                  ink: AppColors.onSoftAccent,
                  children: [
                    TravelText(
                      "Only your itinerary stops, dates, and route summary are shared. Private group messages and mood signals are never included.",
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
                  children: [TravelText("Link access")],
                ),
                TravelPanel(
                  horizontal: true,
                  gap: Space.md,
                  center: true,
                  between: true,
                  stretch: true,
                  minHeight: Space.touchTarget,
                  flex: [1, 0],
                  children: [
                    TravelPanel(
                      children: [
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.onSurface,
                          children: [TravelText("Anyone with the link")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [
                            TravelText("Hidden from public Explore catalogue"),
                          ],
                        ),
                      ],
                    ),
                    TravelField(
                      kind: "radio",
                      hint: "",
                      initial: "",
                      checked: true,
                    ),
                  ],
                ),
                TravelPanel(
                  horizontal: true,
                  gap: Space.md,
                  center: true,
                  between: true,
                  stretch: true,
                  minHeight: Space.touchTarget,
                  padding: EdgeInsets.fromLTRB(0, Space.sm, 0, 0),
                  border: AppColors.border,
                  side: "t",
                  flex: [1, 0],
                  children: [
                    TravelPanel(
                      children: [
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.onSurface,
                          children: [TravelText("Public in Shared Plans")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [
                            TravelText(
                              "Discoverable by other WANDARAYA travelers",
                            ),
                          ],
                        ),
                      ],
                    ),
                    TravelField(kind: "radio", hint: "", initial: ""),
                  ],
                ),
              ],
            ),
            TravelPanel(
              gap: Space.sm,
              stretch: true,
              children: [
                TravelButton(
                  "preview",
                  control: 1,
                  group: 0,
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
                      TravelIcon("content_copy", size: 18),
                      TravelPanel(
                        style: TypeScale.labelLg,
                        children: [TravelText("Copy sanitized share link")],
                      ),
                    ],
                  ),
                ),
                TravelButton(
                  "l09",
                  control: 2,
                  group: 0,
                  child: TravelPanel(
                    center: true,
                    middle: true,
                    stretch: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                    background: AppColors.errorContainer,
                    border: Color(0x4dE85D5D),
                    radius: Corners.md,
                    style: TypeScale.labelMd,
                    ink: AppColors.errorText,
                    children: [
                      TravelPanel(
                        style: TypeScale.labelMd,
                        children: [TravelText("Revoke share link")],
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
      side: "b",
      flex: [0, 1],
      children: [
        TravelButton(
          "back",
          control: 0,
          group: 1,
          label: "Back",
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
              children: [TravelText("Share Trip Snapshot")],
            ),
            TravelPanel(
              style: TypeScale.bodySm,
              ink: AppColors.muted,
              children: [TravelText("Hill Country & Coast · v1.1")],
            ),
          ],
        ),
      ],
    ),
  );
}
