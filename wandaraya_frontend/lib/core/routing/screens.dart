// Generated from Stitch by tool/stitch/native.cjs.
import 'package:material_ui/material_ui.dart';
import 'package:wandaraya_frontend/features/auth/presentation/a01_splash_screen.dart';
import 'package:wandaraya_frontend/features/auth/presentation/a02_welcome_screen.dart';
import 'package:wandaraya_frontend/features/auth/presentation/a03_language_selection_screen.dart';
import 'package:wandaraya_frontend/features/auth/presentation/a04_login_screen.dart';
import 'package:wandaraya_frontend/features/auth/presentation/a05_register_screen.dart';
import 'package:wandaraya_frontend/features/auth/presentation/a06_email_verification_screen.dart';
import 'package:wandaraya_frontend/features/auth/presentation/a07_forgot_password_screen.dart';
import 'package:wandaraya_frontend/features/auth/presentation/a08_reset_password_screen.dart';
import 'package:wandaraya_frontend/features/auth/presentation/a09_permissions_screen.dart';
import 'package:wandaraya_frontend/features/auth/presentation/a10_session_expired_screen.dart';
import 'package:wandaraya_frontend/features/onboarding/presentation/b01_onboarding_introduction_screen.dart';
import 'package:wandaraya_frontend/features/onboarding/presentation/b02_conversational_language_detection_screen.dart';
import 'package:wandaraya_frontend/features/onboarding/presentation/b03_travel_intent_screen.dart';
import 'package:wandaraya_frontend/features/onboarding/presentation/b04_interests_screen.dart';
import 'package:wandaraya_frontend/features/onboarding/presentation/b05_dates_duration_screen.dart';
import 'package:wandaraya_frontend/features/onboarding/presentation/b06_budget_screen.dart';
import 'package:wandaraya_frontend/features/onboarding/presentation/b07_travel_preferences_screen.dart';
import 'package:wandaraya_frontend/features/onboarding/presentation/b08_mood_vibe_screen.dart';
import 'package:wandaraya_frontend/features/onboarding/presentation/b09_ai_extracted_preferences_screen.dart';
import 'package:wandaraya_frontend/features/onboarding/presentation/b10_consent_screen.dart';
import 'package:wandaraya_frontend/features/onboarding/presentation/b11_completion_screen.dart';
import 'package:wandaraya_frontend/features/discovery/presentation/c01_home_screen.dart';
import 'package:wandaraya_frontend/features/discovery/presentation/c01_home_desktop_screen.dart';
import 'package:wandaraya_frontend/features/discovery/presentation/c01_home_tablet_screen.dart';
import 'package:wandaraya_frontend/features/discovery/presentation/c02_explore_places_screen.dart';
import 'package:wandaraya_frontend/features/discovery/presentation/c05_category_directory_screen.dart';
import 'package:wandaraya_frontend/features/discovery/presentation/c07_filter_sheet_screen.dart';
import 'package:wandaraya_frontend/features/discovery/presentation/c08_map_discovery_screen.dart';
import 'package:wandaraya_frontend/features/discovery/presentation/c08_map_discovery_desktop_screen.dart';
import 'package:wandaraya_frontend/features/discovery/presentation/c08_map_discovery_tablet_screen.dart';
import 'package:wandaraya_frontend/features/discovery/presentation/c09_destination_detail_screen.dart';
import 'package:wandaraya_frontend/features/discovery/presentation/c10_why_recommended_screen.dart';
import 'package:wandaraya_frontend/features/discovery/presentation/c11_weather_context_screen.dart';
import 'package:wandaraya_frontend/features/discovery/presentation/c12_poya_event_calendar_screen.dart';
import 'package:wandaraya_frontend/features/discovery/presentation/c14_saved_destinations_screen.dart';
import 'package:wandaraya_frontend/features/trips/presentation/h01_my_trips_screen.dart';
import 'package:wandaraya_frontend/features/trips/presentation/h02_trip_detail_explorer_screen.dart';
import 'package:wandaraya_frontend/features/trips/presentation/h02_trip_explorer_desktop_screen.dart';
import 'package:wandaraya_frontend/features/trips/presentation/h02_trip_explorer_tablet_screen.dart';
import 'package:wandaraya_frontend/features/trips/presentation/h03_trip_history_screen.dart';
import 'package:wandaraya_frontend/features/notifications/presentation/h04_notifications_inbox_screen.dart';
import 'package:wandaraya_frontend/features/profile/presentation/h05_profile_screen.dart';
import 'package:wandaraya_frontend/features/settings/presentation/h07_travel_preferences_screen.dart';
import 'package:wandaraya_frontend/features/settings/presentation/h08_language_settings_screen.dart';
import 'package:wandaraya_frontend/features/settings/presentation/h09_notification_settings_screen.dart';
import 'package:wandaraya_frontend/features/settings/presentation/h10_privacy_consent_screen.dart';
import 'package:wandaraya_frontend/features/settings/presentation/h11_security_screen.dart';
import 'package:wandaraya_frontend/features/settings/presentation/h12_data_controls_screen.dart';
import 'package:wandaraya_frontend/features/settings/presentation/h13_help_center_screen.dart';
import 'package:wandaraya_frontend/features/settings/presentation/h14_about_wandaraya_screen.dart';
import 'package:wandaraya_frontend/features/trips/presentation/h16_resume_planning_screen.dart';
import 'package:wandaraya_frontend/features/trips/presentation/h19_planned_places_checklist_screen.dart';
import 'package:wandaraya_frontend/features/trips/presentation/h20_duplicate_trip_screen.dart';
import 'package:wandaraya_frontend/admin/presentation/i01_admin_login_screen.dart';
import 'package:wandaraya_frontend/admin/presentation/i02_admin_overview_screen.dart';
import 'package:wandaraya_frontend/admin/presentation/i03_destination_management_screen.dart';
import 'package:wandaraya_frontend/admin/presentation/i04_destination_editor_screen.dart';
import 'package:wandaraya_frontend/admin/presentation/i05_data_source_registry_screen.dart';
import 'package:wandaraya_frontend/admin/presentation/i06_ingestion_monitoring_screen.dart';
import 'package:wandaraya_frontend/admin/presentation/i08_context_configuration_screen.dart';
import 'package:wandaraya_frontend/admin/presentation/i11_group_research_dashboard_screen.dart';
import 'package:wandaraya_frontend/admin/presentation/i14_agent_orchestration_screen.dart';
import 'package:wandaraya_frontend/admin/presentation/i15_research_evaluation_screen.dart';
import 'package:wandaraya_frontend/admin/presentation/i16_user_management_screen.dart';
import 'package:wandaraya_frontend/admin/presentation/i17_consent_administration_screen.dart';
import 'package:wandaraya_frontend/admin/presentation/i18_feedback_issue_queue_screen.dart';
import 'package:wandaraya_frontend/admin/presentation/i19_audit_logs_screen.dart';
import 'package:wandaraya_frontend/features/ready_made_trips/presentation/j01_ready_made_trips_screen.dart';
import 'package:wandaraya_frontend/features/ready_made_trips/presentation/j07_ready_made_trip_details_screen.dart';
import 'package:wandaraya_frontend/features/ready_made_trips/presentation/j15_adapted_itinerary_review_screen.dart';
import 'package:wandaraya_frontend/features/chats/presentation/k01_chats_inbox_screen.dart';
import 'package:wandaraya_frontend/features/chats/presentation/k02_new_trip_chat_screen.dart';
import 'package:wandaraya_frontend/features/chats/presentation/k03_group_chat_entry_screen.dart';
import 'package:wandaraya_frontend/features/chats/presentation/k04_mixed_language_conversation_screen.dart';
import 'package:wandaraya_frontend/features/chats/presentation/k05_agent_trigger_acknowledgement_screen.dart';
import 'package:wandaraya_frontend/features/chats/presentation/k06_missing_information_request_screen.dart';
import 'package:wandaraya_frontend/features/chats/presentation/k07_conflicting_information_screen.dart';
import 'package:wandaraya_frontend/features/trip_planning/presentation/k08_pinned_editable_trip_brief_screen.dart';
import 'package:wandaraya_frontend/features/trip_planning/presentation/k09_group_vibe_processing_screen.dart';
import 'package:wandaraya_frontend/features/trip_planning/presentation/k10_joint_recommendation_progress_screen.dart';
import 'package:wandaraya_frontend/features/trip_planning/presentation/k11_chat_workspace_desktop_screen.dart';
import 'package:wandaraya_frontend/features/trip_planning/presentation/k11_chat_workspace_tablet_screen.dart';
import 'package:wandaraya_frontend/features/trip_planning/presentation/k11_inline_destination_recommendations_screen.dart';
import 'package:wandaraya_frontend/features/trip_planning/presentation/k12_destination_shortlist_screen.dart';
import 'package:wandaraya_frontend/features/trip_planning/presentation/k13_group_disagreement_vote_screen.dart';
import 'package:wandaraya_frontend/features/trip_planning/presentation/k14_finalize_selected_places_screen.dart';
import 'package:wandaraya_frontend/features/trip_planning/presentation/k15_route_optimization_progress_screen.dart';
import 'package:wandaraya_frontend/features/trip_planning/presentation/k16_inline_optimized_route_options_screen.dart';
import 'package:wandaraya_frontend/features/trip_planning/presentation/k17_no_feasible_route_screen.dart';
import 'package:wandaraya_frontend/features/trip_planning/presentation/k18_confirm_route_transport_screen.dart';
import 'package:wandaraya_frontend/features/trip_planning/presentation/k19_overnight_stay_detection_screen.dart';
import 'package:wandaraya_frontend/features/trip_planning/presentation/k20_night_by_night_hotel_suggestions_screen.dart';
import 'package:wandaraya_frontend/features/trip_planning/presentation/k21_accommodation_comparison_screen.dart';
import 'package:wandaraya_frontend/features/trip_planning/presentation/k22_hotel_detail_screen.dart';
import 'package:wandaraya_frontend/features/trip_planning/presentation/k23_stay_selection_summary_screen.dart';
import 'package:wandaraya_frontend/features/trip_planning/presentation/k24_lodging_route_budget_revalidation_screen.dart';
import 'package:wandaraya_frontend/features/trip_planning/presentation/k25_complete_itinerary_card_in_chat_screen.dart';
import 'package:wandaraya_frontend/features/trip_planning/presentation/k26_final_approval_screen.dart';
import 'package:wandaraya_frontend/features/trip_planning/presentation/k27_confirmed_trip_pinned_in_chat_screen.dart';
import 'package:wandaraya_frontend/features/trip_planning/presentation/k28_chat_monitoring_card_screen.dart';
import 'package:wandaraya_frontend/features/trip_planning/presentation/k29_proactive_disruption_message_screen.dart';
import 'package:wandaraya_frontend/features/trip_planning/presentation/k30_replan_clarification_screen.dart';
import 'package:wandaraya_frontend/features/trip_planning/presentation/k31_replan_replacement_selection_screen.dart';
import 'package:wandaraya_frontend/features/trip_planning/presentation/k32_reoptimized_route_lodging_impacts_screen.dart';
import 'package:wandaraya_frontend/features/trip_planning/presentation/k33_inline_before_after_replan_approval_screen.dart';
import 'package:wandaraya_frontend/features/trip_planning/presentation/k34_updated_plan_history_screen.dart';
import 'package:wandaraya_frontend/features/trip_planning/presentation/k35_chat_failure_offline_state_screen.dart';
import 'package:wandaraya_frontend/features/trip_planning/presentation/k36_concurrent_updates_superseded_card_screen.dart';
import 'package:wandaraya_frontend/features/chats/presentation/k37_chat_permissions_privacy_screen.dart';
import 'package:wandaraya_frontend/features/sharing/presentation/l01_shared_plans_discovery_screen.dart';
import 'package:wandaraya_frontend/features/sharing/presentation/l02_shared_itinerary_detail_screen.dart';
import 'package:wandaraya_frontend/features/sharing/presentation/l04_publish_trip_screen.dart';
import 'package:wandaraya_frontend/features/sharing/presentation/l05_share_link_preview_screen.dart';
import 'package:wandaraya_frontend/features/sharing/presentation/l06_my_published_plans_screen.dart';
import 'package:wandaraya_frontend/features/sharing/presentation/l08_report_shared_plan_screen.dart';
import 'package:wandaraya_frontend/features/sharing/presentation/l09_unauthorized_or_revoked_link_screen.dart';

const screens = <String, (String, Widget)>{
  "a01": ("A01 Splash", A01SplashScreen()),
  "a02": ("A02 Welcome", A02WelcomeScreen()),
  "a03": ("A03 Language Selection", A03LanguageSelectionScreen()),
  "a04": ("A04 Login", A04LoginScreen()),
  "a05": ("A05 Register", A05RegisterScreen()),
  "a06": ("A06 Email Verification", A06EmailVerificationScreen()),
  "a07": ("A07 Forgot Password", A07ForgotPasswordScreen()),
  "a08": ("A08 Reset Password", A08ResetPasswordScreen()),
  "a09": ("A09 Permissions", A09PermissionsScreen()),
  "a10": ("A10 Session Expired", A10SessionExpiredScreen()),
  "b01": ("B01 Onboarding Introduction", B01OnboardingIntroductionScreen()),
  "b02": (
    "B02 Conversational Language Detection",
    B02ConversationalLanguageDetectionScreen(),
  ),
  "b03": ("B03 Travel Intent", B03TravelIntentScreen()),
  "b04": ("B04 Interests", B04InterestsScreen()),
  "b05": ("B05 Dates & Duration", B05DatesDurationScreen()),
  "b06": ("B06 Budget", B06BudgetScreen()),
  "b07": ("B07 Travel Preferences", B07TravelPreferencesScreen()),
  "b08": ("B08 Mood & Vibe", B08MoodVibeScreen()),
  "b09": ("B09 AI Extracted Preferences", B09AiExtractedPreferencesScreen()),
  "b10": ("B10 Consent", B10ConsentScreen()),
  "b11": ("B11 Completion", B11CompletionScreen()),
  "c01": ("C01 Home", C01HomeScreen()),
  "c01d": ("C01 Home (Desktop)", C01HomeDesktopScreen()),
  "c01t": ("C01 Home (Tablet)", C01HomeTabletScreen()),
  "c02": ("C02 Explore Places", C02ExplorePlacesScreen()),
  "c05": ("C05 Category Directory", C05CategoryDirectoryScreen()),
  "c07": ("C07 Filter Sheet", C07FilterSheetScreen()),
  "c08": ("C08 Map Discovery", C08MapDiscoveryScreen()),
  "c08d": ("C08 Map Discovery (Desktop)", C08MapDiscoveryDesktopScreen()),
  "c08t": ("C08 Map Discovery (Tablet)", C08MapDiscoveryTabletScreen()),
  "c09": ("C09 Destination Detail", C09DestinationDetailScreen()),
  "c10": ("C10 Why Recommended", C10WhyRecommendedScreen()),
  "c11": ("C11 Weather Context", C11WeatherContextScreen()),
  "c12": ("C12 Poya & Event Calendar", C12PoyaEventCalendarScreen()),
  "c14": ("C14 Saved Destinations", C14SavedDestinationsScreen()),
  "h01": ("H01 My Trips", H01MyTripsScreen()),
  "h02": ("H02 Trip Detail & Explorer", H02TripDetailExplorerScreen()),
  "h02d": ("H02 Trip Explorer (Desktop)", H02TripExplorerDesktopScreen()),
  "h02t": ("H02 Trip Explorer (Tablet)", H02TripExplorerTabletScreen()),
  "h03": ("H03 Trip History", H03TripHistoryScreen()),
  "h04": ("H04 Notifications Inbox", H04NotificationsInboxScreen()),
  "h05": ("H05 Profile", H05ProfileScreen()),
  "h07": ("H07 Travel Preferences", H07TravelPreferencesScreen()),
  "h08": ("H08 Language Settings", H08LanguageSettingsScreen()),
  "h09": ("H09 Notification Settings", H09NotificationSettingsScreen()),
  "h10": ("H10 Privacy & Consent", H10PrivacyConsentScreen()),
  "h11": ("H11 Security", H11SecurityScreen()),
  "h12": ("H12 Data Controls", H12DataControlsScreen()),
  "h13": ("H13 Help Center", H13HelpCenterScreen()),
  "h14": ("H14 About WANDARAYA", H14AboutWandarayaScreen()),
  "h16": ("H16 Resume Planning", H16ResumePlanningScreen()),
  "h19": ("H19 Planned Places Checklist", H19PlannedPlacesChecklistScreen()),
  "h20": ("H20 Duplicate Trip", H20DuplicateTripScreen()),
  "i01": ("I01 Admin Login", I01AdminLoginScreen()),
  "i02": ("I02 Admin Overview", I02AdminOverviewScreen()),
  "i03": ("I03 Destination Management", I03DestinationManagementScreen()),
  "i04": ("I04 Destination Editor", I04DestinationEditorScreen()),
  "i05": ("I05 Data Source Registry", I05DataSourceRegistryScreen()),
  "i06": ("I06 Ingestion Monitoring", I06IngestionMonitoringScreen()),
  "i08": ("I08 Context Configuration", I08ContextConfigurationScreen()),
  "i11": ("I11 Group Research Dashboard", I11GroupResearchDashboardScreen()),
  "i14": ("I14 Agent Orchestration", I14AgentOrchestrationScreen()),
  "i15": ("I15 Research Evaluation", I15ResearchEvaluationScreen()),
  "i16": ("I16 User Management", I16UserManagementScreen()),
  "i17": ("I17 Consent Administration", I17ConsentAdministrationScreen()),
  "i18": ("I18 Feedback & Issue Queue", I18FeedbackIssueQueueScreen()),
  "i19": ("I19 Audit Logs", I19AuditLogsScreen()),
  "j01": ("J01 Ready-Made Trips", J01ReadyMadeTripsScreen()),
  "j07": ("J07 Ready-Made Trip Details", J07ReadyMadeTripDetailsScreen()),
  "j15": ("J15 Adapted Itinerary Review", J15AdaptedItineraryReviewScreen()),
  "k01": ("K01 Chats Inbox", K01ChatsInboxScreen()),
  "k02": ("K02 New Trip Chat", K02NewTripChatScreen()),
  "k03": ("K03 Group Chat Entry", K03GroupChatEntryScreen()),
  "k04": (
    "K04 Mixed-Language Conversation",
    K04MixedLanguageConversationScreen(),
  ),
  "k05": (
    "K05 Agent Trigger & Acknowledgement",
    K05AgentTriggerAcknowledgementScreen(),
  ),
  "k06": (
    "K06 Missing-Information Request",
    K06MissingInformationRequestScreen(),
  ),
  "k07": ("K07 Conflicting Information", K07ConflictingInformationScreen()),
  "k08": ("K08 Pinned Editable Trip Brief", K08PinnedEditableTripBriefScreen()),
  "k09": ("K09 Group Vibe Processing", K09GroupVibeProcessingScreen()),
  "k10": (
    "K10 Joint Recommendation Progress",
    K10JointRecommendationProgressScreen(),
  ),
  "k11d": ("K11 Chat Workspace (Desktop)", K11ChatWorkspaceDesktopScreen()),
  "k11t": ("K11 Chat Workspace (Tablet)", K11ChatWorkspaceTabletScreen()),
  "k11": (
    "K11 Inline Destination Recommendations",
    K11InlineDestinationRecommendationsScreen(),
  ),
  "k12": ("K12 Destination Shortlist", K12DestinationShortlistScreen()),
  "k13": ("K13 Group Disagreement & Vote", K13GroupDisagreementVoteScreen()),
  "k14": ("K14 Finalize Selected Places", K14FinalizeSelectedPlacesScreen()),
  "k15": (
    "K15 Route Optimization Progress",
    K15RouteOptimizationProgressScreen(),
  ),
  "k16": (
    "K16 Inline Optimized Route Options",
    K16InlineOptimizedRouteOptionsScreen(),
  ),
  "k17": ("K17 No Feasible Route", K17NoFeasibleRouteScreen()),
  "k18": ("K18 Confirm Route & Transport", K18ConfirmRouteTransportScreen()),
  "k19": ("K19 Overnight Stay Detection", K19OvernightStayDetectionScreen()),
  "k20": (
    "K20 Night-by-Night Hotel Suggestions",
    K20NightByNightHotelSuggestionsScreen(),
  ),
  "k21": ("K21 Accommodation Comparison", K21AccommodationComparisonScreen()),
  "k22": ("K22 Hotel Detail", K22HotelDetailScreen()),
  "k23": ("K23 Stay Selection Summary", K23StaySelectionSummaryScreen()),
  "k24": (
    "K24 Lodging Route & Budget Revalidation",
    K24LodgingRouteBudgetRevalidationScreen(),
  ),
  "k25": (
    "K25 Complete Itinerary Card in Chat",
    K25CompleteItineraryCardInChatScreen(),
  ),
  "k26": ("K26 Final Approval", K26FinalApprovalScreen()),
  "k27": (
    "K27 Confirmed Trip Pinned in Chat",
    K27ConfirmedTripPinnedInChatScreen(),
  ),
  "k28": ("K28 Chat Monitoring Card", K28ChatMonitoringCardScreen()),
  "k29": (
    "K29 Proactive Disruption Message",
    K29ProactiveDisruptionMessageScreen(),
  ),
  "k30": ("K30 Replan Clarification", K30ReplanClarificationScreen()),
  "k31": (
    "K31 Replan Replacement Selection",
    K31ReplanReplacementSelectionScreen(),
  ),
  "k32": (
    "K32 Reoptimized Route & Lodging Impacts",
    K32ReoptimizedRouteLodgingImpactsScreen(),
  ),
  "k33": (
    "K33 Inline Before/After Replan Approval",
    K33InlineBeforeAfterReplanApprovalScreen(),
  ),
  "k34": ("K34 Updated Plan & History", K34UpdatedPlanHistoryScreen()),
  "k35": (
    "K35 Chat Failure & Offline State",
    K35ChatFailureOfflineStateScreen(),
  ),
  "k36": (
    "K36 Concurrent Updates & Superseded Card",
    K36ConcurrentUpdatesSupersededCardScreen(),
  ),
  "k37": ("K37 Chat Permissions & Privacy", K37ChatPermissionsPrivacyScreen()),
  "l01": ("L01 Shared Plans Discovery", L01SharedPlansDiscoveryScreen()),
  "l02": ("L02 Shared Itinerary Detail", L02SharedItineraryDetailScreen()),
  "l04": ("L04 Publish Trip", L04PublishTripScreen()),
  "l05": ("L05 Share Link Preview", L05ShareLinkPreviewScreen()),
  "l06": ("L06 My Published Plans", L06MyPublishedPlansScreen()),
  "l08": ("L08 Report Shared Plan", L08ReportSharedPlanScreen()),
  "l09": (
    "L09 Unauthorized or Revoked Link",
    L09UnauthorizedOrRevokedLinkScreen(),
  ),
};
