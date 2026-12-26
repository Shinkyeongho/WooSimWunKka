from django.urls import path

from .accounts import views as accounts
from .chatbot import views as chatbot
from .demo.views import demo_recommendations
from .friends import views as friends
from .legacy import views as legacy
from .pages import views as pages
from .recommendation import views as recommendation
from .room import views as room

urlpatterns = [
    # 첫 화면과 계정
    path("", accounts.welcome, name="welcome"),
    path("signup/", accounts.signup_page, name="signup"),
    path("login/", accounts.login_page, name="login"),
    path("login/loading/", pages.login_loading, name="login_loading"),
    path("login/loading-ready-data/", pages.prepare_login_home, name="prepare_login_home"),
    path("guest/start/", accounts.guest_start, name="guest_start"),
    path("logout/", accounts.logout_page, name="logout"),
    path("api/check-member-nickname/", accounts.check_member_nickname, name="check_member_nickname"),

    # 로그인한 뒤의 화면
    path("main/", pages.main_page, name="home"),
    path("main/", pages.main_page, name="index"),
    path("recommend/", pages.recommend_page, name="recommend"),
    path("friends/", pages.friends_page, name="friends"),
    path("friends/visitor/<int:member_id>/", pages.friend_visitor_page, name="friend_visitor"),
    path("profile/", pages.profile_page, name="profile"),
    path("diary/", pages.diary_page, name="diary"),

    # 운동 기록, 방, 우심이
    path("api/account-state/", room.account_state, name="account_state"),
    path("api/workout-calories/", room.add_workout_calories, name="add_workout_calories"),
    path("api/workout-calories/reset/", room.reset_workout_progress, name="reset_workout_progress"),
    path("api/workout-calories/undo/", room.undo_last_workout_calories, name="undo_last_workout_calories"),
    path("api/room-state/", room.room_state_api, name="room_state_api"),
    path("api/room-state/<int:member_id>/", room.room_state_api, name="friend_room_state_api"),
    path("api/dragon-character/", room.dragon_character_api, name="dragon_character_api"),

    # 친구
    path("api/friends/", friends.friends_api, name="friends_api"),
    path("api/friends/lookup/", friends.friend_lookup_api, name="friend_lookup_api"),
    path("api/friends/add/", friends.add_friend_api, name="add_friend_api"),
    path("api/friend-requests/", friends.friend_requests_api, name="friend_requests_api"),
    path("api/friend-requests/respond/", friends.respond_friend_request_api, name="respond_friend_request_api"),
    path("api/friend-notes/", friends.friend_notes_api, name="friend_notes_api"),
    path("api/friend-notes/create/", friends.create_friend_note_api, name="create_friend_note_api"),

    # 추천
    path("api/live-recommendations/", recommendation.live_recommendations, name="live_recommendations"),
    path("api/selected-recommendation/", recommendation.select_recommendation_api, name="select_recommendation"),

    # AI 코치 (OpenAI API 키는 Django 서버에만 둔다)
    path("api/chatbot/", chatbot.chatbot_message, name="chatbot_message"),
    path("api/chatbot/clear/", chatbot.chatbot_clear, name="chatbot_clear"),

    # 일부 브라우저 확장 프로그램이 /api/나 recommendations 경로를 막을 때 쓰는 다른 이름
    path("account-state-data/", room.account_state, name="account_state_data"),
    path("workout-calories-data/", room.add_workout_calories, name="workout_calories_data"),
    path("api/nearby-facilities/", recommendation.live_recommendations, name="nearby_facilities"),
    path("nearby-facilities-data/", recommendation.live_recommendations, name="nearby_facilities_data"),

    # 예전 주소와 개발용 추천
    path("recommend/home/", legacy.recommend_home, name="recommend_home"),
    path("recommend/custom/", legacy.recommend_custom, name="recommend_custom"),
    path("local/", legacy.local_consumption, name="local_consumption"),
    path("profile/clear/", legacy.clear_profile, name="profile_clear"),
    path("api/check-nickname/", legacy.check_nickname, name="check_nickname"),
    path("demo-api/recommendations/", demo_recommendations, name="profile_demo_recommendations"),
]
