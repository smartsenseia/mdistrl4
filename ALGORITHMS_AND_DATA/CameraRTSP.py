# classe a ser colocada na pasta ALGORITHMS_AND_DATA

import cv2
import time
import threading


class CameraRTSP:
    def __init__(self, url):
        self.url = url

        self.cap = None
        self.frame = None

        self.running = False
        self.thread = None

        # Protege o acesso ao frame entre threads
        self.lock = threading.Lock()


    def start(self):
        if self.running:
            return

        self.running = True

        self.thread = threading.Thread(
            target=self._capture_loop,
            daemon=True
        )

        self.thread.start()


    def _capture_loop(self):
        while self.running:
            try:
                print("Conectando na câmera...")

                self.cap = cv2.VideoCapture(
                    self.url,
                    cv2.CAP_FFMPEG
                )

                if not self.cap.isOpened():
                    raise Exception(
                        "Não foi possível abrir o RTSP"
                    )

                print("Câmera conectada!")

                while self.running:
                    ret, frame = self.cap.read()

                    if not ret:
                        raise Exception(
                            "Perda de sinal da câmera"
                        )

                    # Guarda o frame mais recente
                    with self.lock:
                        self.frame = frame

            except Exception as e:
                print(f"Erro na câmera: {e}")

                if self.running:
                    print("Reconectando em 2 segundos...")
                    time.sleep(2)

            finally:
                if self.cap is not None:
                    self.cap.release()
                    self.cap = None


    def get_frame(self):
        with self.lock:
            if self.frame is None:
                return None

            # Retorna uma cópia para evitar conflito
            return self.frame.copy()


    def stop(self):
        print("Encerrando câmera...")

        self.running = False

        if self.cap is not None:
            self.cap.release()

        if self.thread is not None:
            self.thread.join(timeout=2)

        print("Câmera encerrada.")