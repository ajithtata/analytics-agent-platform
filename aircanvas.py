import cv2
import mediapipe as mp
import numpy as np
from collections import deque


# ============================================================
# CONFIGURATION
# ============================================================

CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480

CANVAS_WIDTH = 640
CANVAS_HEIGHT = 480

BRUSH_THICKNESS = 8
ERASER_THICKNESS = 40

# Colors in BGR format
COLORS = {
    "r": (0, 0, 255),       # Red
    "g": (0, 255, 0),       # Green
    "b": (255, 0, 0),       # Blue
    "y": (0, 255, 255),     # Yellow
    "p": (255, 0, 255),     # Purple
    "w": (255, 255, 255),   # White
}

current_color = COLORS["r"]

drawing_enabled = True
eraser_enabled = False


# ============================================================
# MEDIAPIPE INITIALIZATION
# ============================================================

mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils

hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7
)


# ============================================================
# CAMERA
# ============================================================

cap = cv2.VideoCapture(0)

cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)


# ============================================================
# CANVAS
# ============================================================

canvas = np.zeros(
    (CANVAS_HEIGHT, CANVAS_WIDTH, 3),
    dtype=np.uint8
)


# Store previous finger positions
points = deque(maxlen=2)


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def fingers_up(hand_landmarks):
    """
    Determine which fingers are up.

    Returns:
        [thumb, index, middle, ring, pinky]
    """

    landmarks = hand_landmarks.landmark

    fingers = []

    # --------------------------------------------------------
    # Thumb
    # --------------------------------------------------------

    if landmarks[4].x < landmarks[3].x:
        fingers.append(1)
    else:
        fingers.append(0)

    # --------------------------------------------------------
    # Other fingers
    # --------------------------------------------------------

    finger_tips = [8, 12, 16, 20]
    finger_pips = [6, 10, 14, 18]

    for tip, pip in zip(finger_tips, finger_pips):

        if landmarks[tip].y < landmarks[pip].y:
            fingers.append(1)
        else:
            fingers.append(0)

    return fingers


def draw_text(frame, text, position, color=(255, 255, 255), scale=0.7):
    cv2.putText(
        frame,
        text,
        position,
        cv2.FONT_HERSHEY_SIMPLEX,
        scale,
        color,
        2,
        cv2.LINE_AA
    )


def draw_toolbar(frame):

    # Background
    cv2.rectangle(
        frame,
        (0, 0),
        (640, 80),
        (30, 30, 30),
        -1
    )

    draw_text(
        frame,
        "AIR CANVAS",
        (20, 30),
        (0, 255, 0),
        0.8
    )

    draw_text(
        frame,
        "R:Red  G:Green  B:Blue  Y:Yellow  P:Purple",
        (20, 55),
        (255, 255, 255),
        0.45
    )


def clear_canvas():
    global canvas

    canvas[:] = 0


# ============================================================
# MAIN LOOP
# ============================================================

while True:

    success, frame = cap.read()

    if not success:
        print("Unable to read camera.")
        break

    # Mirror camera
    frame = cv2.flip(frame, 1)

    # Convert BGR -> RGB
    rgb_frame = cv2.cvtColor(
        frame,
        cv2.COLOR_BGR2RGB
    )

    # MediaPipe processing
    results = hands.process(rgb_frame)

    # --------------------------------------------------------
    # Draw toolbar
    # --------------------------------------------------------

    draw_toolbar(frame)

    # --------------------------------------------------------
    # Hand detected
    # --------------------------------------------------------

    if results.multi_hand_landmarks:

        for hand_landmarks in results.multi_hand_landmarks:

            # Draw hand landmarks
            mp_drawing.draw_landmarks(
                frame,
                hand_landmarks,
                mp_hands.HAND_CONNECTIONS
            )

            fingers = fingers_up(hand_landmarks)

            thumb = fingers[0]
            index = fingers[1]
            middle = fingers[2]
            ring = fingers[3]
            pinky = fingers[4]

            # ------------------------------------------------
            # Finger status
            # ------------------------------------------------

            draw_text(
                frame,
                f"Index: {index}",
                (20, 120),
                (0, 255, 0)
            )

            draw_text(
                frame,
                f"Middle: {middle}",
                (20, 150),
                (0, 255, 0)
            )

            draw_text(
                frame,
                f"Ring: {ring}",
                (20, 180),
                (0, 255, 0)
            )

            draw_text(
                frame,
                f"Pinky: {pinky}",
                (20, 210),
                (0, 255, 0)
            )

            # ------------------------------------------------
            # Index fingertip
            # ------------------------------------------------

            index_tip = hand_landmarks.landmark[8]

            x = int(index_tip.x * CANVAS_WIDTH)
            y = int(index_tip.y * CANVAS_HEIGHT)

            # Keep inside canvas
            x = max(0, min(x, CANVAS_WIDTH - 1))
            y = max(0, min(y, CANVAS_HEIGHT - 1))

            # ------------------------------------------------
            # DRAWING MODE
            #
            # Index finger UP
            # Middle finger DOWN
            #
            # = Draw
            # ------------------------------------------------

            if index == 1 and middle == 0:

                drawing_enabled = True
                eraser_enabled = False

                points.append((x, y))

                if len(points) == 2:

                    cv2.line(
                        canvas,
                        points[0],
                        points[1],
                        current_color,
                        BRUSH_THICKNESS,
                        cv2.LINE_AA
                    )

                # Highlight fingertip
                cv2.circle(
                    frame,
                    (x, y),
                    10,
                    current_color,
                    -1
                )

            # ------------------------------------------------
            # ERASER MODE
            #
            # Index + Middle fingers UP
            # ------------------------------------------------

            elif index == 1 and middle == 1:

                drawing_enabled = False
                eraser_enabled = True

                points.clear()

                cv2.circle(
                    frame,
                    (x, y),
                    15,
                    (255, 255, 255),
                    2
                )

                cv2.circle(
                    canvas,
                    (x, y),
                    ERASER_THICKNESS,
                    (0, 0, 0),
                    -1
                )

            # ------------------------------------------------
            # FIST / NO FINGER
            #
            # Stop drawing
            # ------------------------------------------------

            else:

                points.clear()

                drawing_enabled = False
                eraser_enabled = False


    # ========================================================
    # COMBINE CAMERA + CANVAS
    # ========================================================

    canvas_display = canvas.copy()

    # Add title to canvas
    cv2.rectangle(
        canvas_display,
        (0, 0),
        (640, 50),
        (20, 20, 20),
        -1
    )

    draw_text(
        canvas_display,
        "VIRTUAL CANVAS",
        (20, 32),
        (0, 255, 0),
        0.7
    )

    # --------------------------------------------------------
    # Status
    # --------------------------------------------------------

    if drawing_enabled:
        status = "DRAWING"
        status_color = current_color

    elif eraser_enabled:
        status = "ERASER"
        status_color = (255, 255, 255)

    else:
        status = "READY"
        status_color = (0, 255, 255)

    draw_text(
        frame,
        status,
        (20, 250),
        status_color,
        0.8
    )

    # --------------------------------------------------------
    # Side-by-side display
    # --------------------------------------------------------

    combined = np.hstack(
        (frame, canvas_display)
    )

    cv2.imshow(
        "Air Canvas - MediaPipe Hand Tracking",
        combined
    )

    # ========================================================
    # KEYBOARD CONTROLS
    # ========================================================

    key = cv2.waitKey(1) & 0xFF

    # Quit
    if key == ord("q"):
        break

    # Clear
    elif key == ord("c"):
        clear_canvas()

    # Colors
    elif key == ord("r"):
        current_color = COLORS["r"]

    elif key == ord("g"):
        current_color = COLORS["g"]

    elif key == ord("b"):
        current_color = COLORS["b"]

    elif key == ord("y"):
        current_color = COLORS["y"]

    elif key == ord("p"):
        current_color = COLORS["p"]

    elif key == ord("w"):
        current_color = COLORS["w"]


# ============================================================
# CLEANUP
# ============================================================

cap.release()
hands.close()
cv2.destroyAllWindows()