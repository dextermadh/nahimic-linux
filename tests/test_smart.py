"""Smart mode must follow the playing application without disturbing playback."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_routing
from smart import choose, classify
import backend


def stream(**properties):
    return {'properties': {key.replace('_', '.'): value for key, value in properties.items()}}


class ClassifyTest(unittest.TestCase):
    def test_real_stream_properties(self):
        for properties, expected in [
                ({'application_name': 'Spotify', 'media_role': 'music'}, 'Music'),
                ({'application_process_binary': 'vlc.bin', 'media_role': 'video'}, 'Movie'),
                ({'application_name': 'WEBRTC VoiceEngine', 'application_process_binary': 'Discord'}, 'Communication'),
                ({'application_name': 'eldenring.exe', 'application_process_binary': 'wine64-preloader'}, 'Gaming'),
                ({'application_name': 'supertux2', 'media_role': 'Game'}, 'Gaming'),
                ({'application_name': 'Firefox', 'application_process_binary': 'firefox'}, 'Movie'),
                ({'application_name': 'canberra', 'media_role': 'event'}, None)]:
            self.assertEqual(classify(stream(**properties)['properties']), expected, properties)

    def test_priority_and_unknown_streams(self):
        game, call = stream(media_role='game'), stream(application_name='Discord')
        self.assertEqual(choose([call, game]), 'Gaming')
        self.assertIsNone(choose([stream(application_name='unknown')]))
        self.assertIsNone(choose([]))


class SmartServiceTest(test_routing.RoutingTest):
    # Reuse the routing fixture only; its own tests run in test_routing.
    def setUp(self):
        super().setUp()
        self.switch = Mock()
        self.router.switch_profile = self.switch
        self.now = 100.0
        clock = patch('desktop_audio.time.monotonic', side_effect=lambda: self.now)
        clock.start(); self.addCleanup(clock.stop)

    def smart(self, value, enabled=True):
        (self.work / 'preferences.json').write_text(json.dumps({'enabled': enabled, 'smart': value}))

    def play(self, name, after=0):
        self.streams[1]['properties'] = {'application.name': name}
        self.router.tick(); self.now += after; self.router.tick()

    def test_switches_once_after_the_choice_holds(self):
        self.smart(True)
        self.play('Spotify', 1); self.switch.assert_not_called()
        self.play('Spotify', 2); self.play('Spotify', 60)
        self.switch.assert_called_once_with('Music')
        self.router.tick()
        self.assertEqual(json.loads((self.work / 'desktop-state.json').read_text())['smart_profile'], 'Music')
        self.play('vlc', 1); self.play('Spotify', 3)
        self.switch.assert_called_once()
        self.play('vlc', 3); self.assertEqual(self.switch.call_args.args, ('Movie',))
        self.play('unknown', 9); self.assertEqual(self.switch.call_count, 2)

    def test_off_or_disabled_never_switches_and_failure_keeps_playing(self):
        self.play('Spotify', 9)
        self.smart(True, enabled=False); self.play('Spotify', 9)
        self.switch.assert_not_called()
        self.smart(True); self.switch.side_effect = RuntimeError('control failed')
        with patch('builtins.print'): self.play('Spotify', 3)
        self.play('Spotify', 5); self.assertEqual(self.switch.call_count, 1)
        self.switch.side_effect = None; self.play('Spotify', 30)
        self.assertEqual(self.switch.call_count, 2)


for name in [n for n in dir(test_routing.RoutingTest) if n.startswith('test_')]:
    setattr(SmartServiceTest, name, None)


class BackendSmartTest(unittest.TestCase):
    def test_manual_choice_wins_over_a_waiting_smart_switch(self):
        import tempfile
        with tempfile.TemporaryDirectory(dir='/tmp') as directory, \
             patch.object(backend, 'RUNTIME', Path(directory)):
            path = Path(directory) / 'preferences.json'
            path.write_text('{"enabled": true}')
            b = backend.Backend(); b.control = Mock(return_value='global_profile id=x name=Movie\n')
            self.assertTrue(b.profile('Smart')['smart'])
            b.smart_switch('Music'); self.assertEqual(b.control.call_args.args[0], '--global-profile')
            self.assertFalse(b.profile('Movie')['smart'])
            b.control.reset_mock(); b.smart_switch('Music'); b.control.assert_not_called()
            b.enabled(False); self.assertEqual(json.loads(path.read_text()), {'enabled': False, 'smart': False})


if __name__ == '__main__': unittest.main()
