import cv2
import mediapipe as mp
import pyautogui
import math
import numpy as np
import time
from ctypes import cast, POINTER
from comtypes import CLSCTX_ALL
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
import screen_brightness_control as sbc

# Disable pyautogui failsafe
pyautogui.FAILSAFE = False

# Initialize mediapipe
mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils
hands = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7, min_tracking_confidence=0.7)

# Screen info
screen_w, screen_h = pyautogui.size()

# Audio setup
devices = AudioUtilities.GetSpeakers()
interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
volume = cast(interface, POINTER(IAudioEndpointVolume))
vol_min, vol_max = volume.GetVolumeRange()[0], volume.GetVolumeRange()[1]

# Camera
cam = cv2.VideoCapture(0)
if not cam.isOpened():
    raise RuntimeError("❌ Camera not accessible. Try another index (e.g., cv2.VideoCapture(1)).")

# Helper: check fingers up
def fingers_up(hand_landmarks):
    lm = hand_landmarks.landmark
    fingers = []
    # Thumb (x-axis)
    fingers.append(1 if lm[4].x < lm[3].x else 0)
    # Other fingers (y-axis)
    tips = [8, 12, 16, 20]
    for tip in tips:
        fingers.append(1 if lm[tip].y < lm[tip - 2].y else 0)
    return fingers

# Variables
vol_bar, bright_bar = 0, 0
last_scroll_time = time.time()

print("✅ Hand Gesture Control Started... Press ESC to exit.")

try:
    while True:
        ret, frame = cam.read()
        if not ret:
            continue

        frame = cv2.flip(frame, 1)
        h, w, _ = frame.shape
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(rgb)

        if results.multi_hand_landmarks:
            for hand in results.multi_hand_landmarks:
                mp_drawing.draw_landmarks(frame, hand, mp_hands.HAND_CONNECTIONS)
                lm = hand.landmark

                # Landmark positions
                x_thumb, y_thumb = int(lm[4].x * w), int(lm[4].y * h)
                x_index, y_index = int(lm[8].x * w), int(lm[8].y * h)
                x_middle, y_middle = int(lm[12].x * w), int(lm[12].y * h)
                x_ring, y_ring = int(lm[16].x * w), int(lm[16].y * h)
                x_pinky, y_pinky = int(lm[20].x * w), int(lm[20].y * h)

                fingers = fingers_up(hand)

                # 🖱️ Mouse Move – index up only
                if fingers == [0, 1, 0, 0, 0]:
                    mouse_x = np.interp(x_index, [0, w], [0, screen_w])
                    mouse_y = np.interp(y_index, [0, h], [0, screen_h])
                    pyautogui.moveTo(mouse_x, mouse_y, _pause=False)
                    cv2.putText(frame, "Mouse Move", (40, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 0), 3)

                # 🖱️ Mouse Click – thumb touches index
                click_dist = math.hypot(x_index - x_thumb, y_index - y_thumb)
                if click_dist < 35 and fingers[1] == 1:
                    pyautogui.click()
                    cv2.putText(frame, "Mouse Click", (40, 90), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 3)

                # 🔊 Volume Control – thumb + index distance
                if fingers[0] == 1 and fingers[1] == 1 and fingers[2:] == [0, 0, 0]:
                    vol_dist = math.hypot(x_index - x_thumb, y_index - y_thumb)
                    vol_level = np.interp(vol_dist, [20, 200], [vol_min, vol_max])
                    volume.SetMasterVolumeLevel(vol_level, None)
                    vol_bar = np.interp(vol_dist, [20, 200], [0, 100])
                    cv2.putText(frame, f'Volume: {int(vol_bar)}%', (40, 130),
                                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 3)

                # 💡 Brightness Control – thumb + pinky distance
                if fingers[0] == 1 and fingers[4] == 1 and fingers[1:4] == [0, 0, 0]:
                    bright_dist = math.hypot(x_thumb - x_pinky, y_thumb - y_pinky)
                    bright_bar = np.interp(bright_dist, [30, 200], [0, 100])
                    sbc.set_brightness(int(bright_bar))
                    cv2.putText(frame, f'Brightness: {int(bright_bar)}%', (40, 170),
                                cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 0), 3)

                # 📜 Scroll Up – index + middle up
                if fingers == [0, 1, 1, 0, 0]:
                    if time.time() - last_scroll_time > 0.3:
                        pyautogui.scroll(300)
                        last_scroll_time = time.time()
                        cv2.putText(frame, "Scroll Up", (40, 210),
                                    cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 0, 255), 3)

                # 📜 Scroll Down – ring + pinky up
                if fingers == [0, 0, 0, 1, 1]:
                    if time.time() - last_scroll_time > 0.3:
                        pyautogui.scroll(-300)
                        last_scroll_time = time.time()
                        cv2.putText(frame, "Scroll Down", (40, 250),
                                    cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 0, 0), 3)

        # Volume and Brightness Bars
        cv2.rectangle(frame, (580, 100), (630, 400), (0, 255, 0), 3)
        cv2.rectangle(frame, (580, int(400 - (vol_bar * 3))), (630, 400), (0, 255, 0), -1)
        cv2.putText(frame, "VOL", (580, 430), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

        cv2.rectangle(frame, (700, 100), (750, 400), (255, 255, 0), 3)
        cv2.rectangle(frame, (700, int(400 - (bright_bar * 3))), (750, 400), (255, 255, 0), -1)
        cv2.putText(frame, "BRT", (700, 430), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)

        cv2.imshow("Hand Gesture Control (Your Custom Gestures)", frame)

        if cv2.waitKey(1) & 0xFF == 27:  # ESC to exit
            break

finally:
    cam.release()
    cv2.destroyAllWindows()