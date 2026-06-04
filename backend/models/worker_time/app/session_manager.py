from threading import Lock
from datetime import datetime
import time

class SessionManager:
    def __init__(self, session_timeout=150):
        self.lock = Lock()
        self.session_timeout = session_timeout
        # active_sessions: plate -> {entry_time: float, last_seen: float, detections: [timestamps], last_snapshot: path}
        self.active_sessions = {}
        # history: list of exited session dicts
        self.history = []

    def register_detection(self, plate: str, timestamp: float, snapshot_path: str = None):
        """Register a detection event for a plate.
        Returns a tuple (is_new_session: bool, session_info: dict)
        """
        with self.lock:
            if plate in self.active_sessions:
                sess = self.active_sessions[plate]
                sess['last_seen'] = timestamp
                sess['detections'].append(timestamp)
                if snapshot_path:
                    sess['last_snapshot'] = snapshot_path
                return False, sess
            else:
                sess = {
                    'plate': plate,
                    'entry_time': timestamp,
                    'last_seen': timestamp,
                    'detections': [timestamp],
                    'last_snapshot': snapshot_path
                }
                self.active_sessions[plate] = sess
                return True, sess

    def get_active_sessions(self):
        with self.lock:
            return dict(self.active_sessions)

    def get_history(self):
        with self.lock:
            return list(self.history)

    def cleanup_expired_sessions(self):
        """Check for sessions where now - last_seen > session_timeout.
        Move them to history and return a list of exited sessions.
        """
        now = time.time()
        exited = []
        with self.lock:
            plates = list(self.active_sessions.keys())
            for plate in plates:
                sess = self.active_sessions[plate]
                if now - sess['last_seen'] > self.session_timeout:
                    total_time = sess['last_seen'] - sess['entry_time']
                    record = {
                        'plate': plate,
                        'entry_time': sess['entry_time'],
                        'exit_time': sess['last_seen'],
                        'total_time_sec': total_time,
                        'detections': list(sess['detections']),
                        'last_snapshot': sess.get('last_snapshot')
                    }
                    self.history.append(record)
                    exited.append(record)
                    del self.active_sessions[plate]
        return exited