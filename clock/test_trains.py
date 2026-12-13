"""Offline GTFS regression tests. No real access keys or requests are needed."""
from datetime import date
from io import BytesIO
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
from zipfile import ZipFile

from serve import Estimates, handler, union
from trains import calendar, instant, pattern


def archive(files):
    buf = BytesIO()
    with ZipFile(buf,'w') as feed:
        for name, text in files.items():
            feed.writestr(name+'.txt', text)
    return ZipFile(buf)


class ScheduleTests(unittest.TestCase):
    def test_midnight_and_dst(self):
        self.assertEqual(instant(date(2026,12,12),'25:11:00').isoformat(),'2026-12-13T01:11:00-05:00')
        self.assertEqual(instant(date(2026,12,9),'110:29:00').isoformat(),'2026-12-13T14:29:00-05:00')
        for day in (date(2026,3,8),date(2026,11,1)):
            self.assertEqual(instant(day,'06:38:00').hour,6)

    def test_additions_and_removals(self):
        with archive({
            'calendar':('service_id,start_date,end_date,monday,tuesday,wednesday,thursday,friday,saturday,sunday\n'
                        'a,20261201,20261231,0,0,0,0,0,0,1\n'),
            'calendar_dates':'service_id,date,exception_type\na,20261206,2\na,20261212,1\n',
        }) as z:
            self.assertEqual(calendar(z,date(2026,12,3),date(2026,12,13))['a'],
                             {date(2026,12,12),date(2026,12,13)})

    def test_sort_filter_and_prior_service_day(self):
        with archive({
            'agency':'agency_timezone\nAmerica/Toronto\n',
            'feed_info':'feed_start_date,feed_end_date\n20261213,20261215\n',
            'calendar_dates':'service_id,date,exception_type\na,20261212,1\n',
            'routes':'route_id,route_type,route_short_name,route_long_name\n1,2,LW,Lakeshore West\n2,3,1,Local bus\n',
            'trips':'trip_id,service_id,route_id\n20261212-LW-212,a,1\nbus,a,2\n',
            'stops':'stop_id,stop_name,stop_lon,stop_lat\nUN,Union,-79.38,43.645\nB,Burlington GO,-79.80,43.33\n',
            'stop_times':('trip_id,stop_id,arrival_time,departure_time,stop_sequence\n'
                          '20261212-LW-212,UN,24:10:00,24:10:00,2\n20261212-LW-212,B,23:20:00,23:20:00,1\n'
                          'bus,UN,24:01:00,24:01:00,2\nbus,B,23:21:00,23:21:00,1\n')
        }) as z:
            result=pattern(z,'regional')
            self.assertEqual(result['dates'],{'2026-12-13':0})
            self.assertEqual(result['patterns'][0],((600,0,-1,1,'212','Burlington','Lakeshore West','LW-212',-1),))


class RealtimeTests(unittest.TestCase):
    now = 1797163200
    def feed(self):
        return {'header':{'timestamp':str(self.now)},'entity':[
            {'trip_update':{'trip':{'trip_id':'20261213-LW-212'},'stop_time_update':[
                {'stop_id':'OTHER','arrival':{'time':self.now+5}},
                {'stop_id':'UN','departure':{'time':str(self.now+135)},'arrival':{'delay':75}}]}},
            {'tripUpdate':{'trip':{'tripId':'20261213-4031','scheduleRelationship':'CANCELED'}}},
            {'trip_update':{'trip':{'trip_id':'20261213-1111'},'stop_time_update':[
                {'stop_id':'UN','schedule_relationship':'SKIPPED'}]}},
            {'tripUpdate':{'trip':{'tripId':'20261213-7777'},'timestamp':self.now-180,
                           'stopTimeUpdate':[{'stopId':'UN','departure':{'delay':97}}]}},
            {'trip_update':{'trip':{'trip_id':'20261213-9999'},'stop_time_update':[
                {'stop_id':'UN','schedule_relationship':'NO_DATA','arrival':{'delay':42}}]}},
        ]}

    def test_union_only(self):
        trips=union(self.feed(),self.now)['trips']
        self.assertEqual(len(trips),3)
        self.assertEqual(trips['20261213-LW-212'],{'departure':{'time':self.now+135},'arrival':{'delay':75}})
        for key in ('20261213-4031','20261213-1111'):
            self.assertTrue(trips[key]['cancelled'])

    def test_stale_and_future(self):
        for now in (self.now+120,self.now-31):
            self.assertIsNone(union(self.feed(),now))
        partial=self.feed()
        partial['header']['incrementality']='DIFFERENTIAL'
        self.assertIsNone(union(partial,self.now))

    def test_local_player_and_updates(self):
        # Drive the HTTP handler with a local byte stream. Neither a network
        # connection nor an open port is needed for these end-to-end requests.
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory/'index.html').write_text('<title>Toronto</title>')

            def get(server, path, site='same-origin', host='localhost:8053'):
                req = f'GET /{path} HTTP/1.0\r\nHost: {host}\r\nSec-Fetch-Site: {site}\r\n\r\n'
                buf = BytesIO()
                stream = SimpleNamespace(makefile=lambda *a: BytesIO(req.encode()), sendall=buf.write)
                with patch.object(server,'log_message'):
                    server(stream,('127.0.0.1',1100),SimpleNamespace(server_port=8053))
                return buf.getvalue()

            offline = handler(directory,None)
            self.assertNotIn(b'rail-updates',get(offline,''))
            self.assertIn(b'404 Not Found',get(offline,'union-updates.json'))
            server = handler(directory,'test-key')
            with patch('serve.read_updates',return_value=union(self.feed(),self.now)) as request:
                page = get(server,'')
                self.assertIn(b'name="rail-updates"',page)
                self.assertNotIn(b'test-key',page)
                endpoint = 'union-updates.json'
                self.assertIn(b'403 Forbidden',get(server,endpoint,site='cross-site'))
                self.assertIn(b'403 Forbidden',get(server,endpoint,host='other.invalid:8053'))
                request.assert_not_called()
                for _ in range(2):
                    result = get(server,endpoint)
                    self.assertIn(b'200 OK',result)
                    self.assertIn(b'application/json',result)
                    self.assertIn(b'20261213-LW-212',result)
                    self.assertNotIn(b'test-key',result)
                self.assertEqual(request.call_count,2)

    def test_failure_is_private_and_cached(self):
        reports=Estimates('test-key')
        def fetch(service,key):
            if service=='regional':
                raise OSError('upstream unavailable '+key)
            return union(self.feed(),self.now)
        with patch('serve.read_updates',side_effect=fetch) as request:
            value=reports.read()
            self.assertIn(b'airport',value)
            self.assertNotIn(b'test-key',value)
            self.assertEqual(value,reports.read())
            self.assertEqual(request.call_count,2)


if __name__=='__main__':
    unittest.main()
