"""Regression: an unknown arrival must not become an arrival on departure day."""
import json
from pathlib import Path
import shutil
import subprocess
import unittest


class FrontendArrivalTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Node.js required')
    def test_unknown_arrival_is_not_a_dated_arrival_event(self):
        html = (Path(__file__).resolve().parents[1] / 'index.html').read_text()
        script = html.split('<script>')[-1].split('</script>')[0]
        script = script.rsplit('init();', 1)[0]
        assertions = '''
        DATA = {meta:{}, avgangar_datum:{}, fartyg_datum:{}};
        const row = bygRad({rederi:'Test', avghamn:'Rostock', ankhamn:'Trelleborg', avgtid:'12:00', anktid:''}, 'Test', '', new Date(2026,9,21));
        if(row._arrDate !== '' || Number.isFinite(row._sortAnk)) throw new Error('Unknown arrival became a dated event');
        const known = bygRad({rederi:'Test', avghamn:'Rostock', ankhamn:'Trelleborg', avgtid:'12:00', anktid:'18:00'}, 'Test', '', new Date(2026,9,21));
        if(known._arrDate !== '2026-10-21') throw new Error('Known arrival lost its date');
        '''
        runner = 'const vm=require("node:vm"); vm.runInNewContext(' + json.dumps(script + assertions) + ', {console, setTimeout,clearTimeout,AbortController});'
        result = subprocess.run(['node', '-e', runner], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)


def kör_js(assertions: str):
    html = (Path(__file__).resolve().parents[1] / 'index.html').read_text()
    script = html.split('<script>')[-1].split('</script>')[0]
    script = script.rsplit('init();', 1)[0]
    runner = 'const vm=require("node:vm"); vm.runInNewContext(' + json.dumps(script + assertions) + ', {console, setTimeout,clearTimeout,AbortController,URLSearchParams});'
    return subprocess.run(['node', '-e', runner], capture_output=True, text=True)


class FrontendUrvalTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Node.js required')
    def test_riktning_per_period(self):
        result = kör_js('''
        const mot = {_motSverige:true, _franSverige:false, _depDate:'2026-12-10', _arrDate:'2026-12-11'};
        const från = {_motSverige:false, _franSverige:true, _depDate:'2026-12-10', _arrDate:'2026-12-10'};
        const R = s => new Set(s);
        if(radRiktning(mot,'2026-12-08','2026-12-10',R(['mot'])) !== 'motsverige') throw new Error('mot saknas');
        if(radRiktning(mot,'2026-12-08','2026-12-10',R(['ank'])) !== null) throw new Error('nattfärja fick ankomst inom perioden');
        if(radRiktning(mot,'2026-12-11','2026-12-11',R(['ank'])) !== 'inkommande') throw new Error('ankomst nästa dag saknas');
        if(radRiktning(mot,'2026-12-10','2026-12-11',R(['mot','ank'])) !== 'motsverige') throw new Error('mot ska vinna när båda väljs');
        if(radRiktning(från,'2026-12-10','2026-12-10',R(['mot','ank'])) !== null) throw new Error('utgående i fel riktning');
        if(radRiktning(från,'2026-12-10','2026-12-10',R(['fran'])) !== 'utgaende') throw new Error('utgående saknas');
        ''')
        self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipUnless(shutil.which('node'), 'Node.js required')
    def test_filter_kortlinjer_och_facettantal(self):
        result = kör_js('''
        const rad = (rederi, avghamn, ankhamn) => ({rederi, avghamn, ankhamn, kategori:'Passagerare', _källtyp:'Live', fartyg:''});
        const rader = [rad('Stena Line','Rostock','Trelleborg'), rad('TT-Line','Rostock','Trelleborg'), rad('Sundbusserne','Helsingør','Helsingborg')];
        const u = nyttUrval();
        if(rader.filter(r=>matcharFilter(r,u)).length !== 2) throw new Error('kortlinje visas trots standardval');
        u.facetter.rederi.add('Sundbusserne');
        if(rader.filter(r=>matcharFilter(r,u)).length !== 1) throw new Error('uttryckligt val av kortlinje ska visas');
        u.facetter.rederi.clear(); u.facetter.ankhamn.add('Trelleborg');
        const antal = räknaFacett(rader, u, 'rederi');
        if(antal.get('Stena Line') !== 1 || antal.has('Sundbusserne')) throw new Error('fel facettantal ' + JSON.stringify([...antal]));
        u.sök = 'sten ros';
        if(rader.filter(r=>matcharFilter(r,u)).length !== 1) throw new Error('sökning matchar fel');
        if(normHamn('Gothenburg Masthugget') !== 'Göteborg') throw new Error('hamnalias saknas');
        ''')
        self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipUnless(shutil.which('node'), 'Node.js required')
    def test_urval_i_adress_tur_och_retur(self):
        result = kör_js('''
        const u = läsUrvalFrånUrl('?fran=2026-12-08&till=2026-12-10&r=mot,ank&rederi=Stena%20Line|TT-Line&ank=Trelleborg&kort=0&q=ros', '2026-12-08');
        if(u.från !== '2026-12-08' || u.till !== '2026-12-10') throw new Error('period');
        if(!u.riktningar.has('ank') || u.riktningar.size !== 2) throw new Error('riktningar');
        if(u.facetter.rederi.size !== 2 || !u.facetter.ankhamn.has('Trelleborg')) throw new Error('facetter');
        if(u.doljKortlinjer || u.sök !== 'ros') throw new Error('kortlinjer/sök');
        const igen = läsUrvalFrånUrl(urvalTillSökdel(u, '2026-12-08'), '2026-12-08');
        if(JSON.stringify([...igen.facetter.rederi]) !== JSON.stringify([...u.facetter.rederi])) throw new Error('tur och retur');
        if(urvalTillSökdel(nyttUrval(), '') !== '' ) throw new Error('standardval ska ge tom adress');
        const std = läsUrvalFrånUrl('', '2026-12-08');
        if(!std.riktningar.has('mot') || std.riktningar.size !== 1 || !std.doljKortlinjer) throw new Error('standard ska vara Mot Sverige utan kortlinjer');
        const fel = läsUrvalFrånUrl('?r=okänd', '2026-12-08');
        if(!fel.riktningar.has('mot')) throw new Error('okänd riktning ska ge standard');
        ''')
        self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipUnless(shutil.which('node'), 'Node.js required')
    def test_export_skriver_ut_urvalet(self):
        result = kör_js('''
        DATA = {meta:{}};
        const u = nyttUrval(); u.från='2026-12-08'; u.till='2026-12-10'; u.facetter.ankhamn.add('Trelleborg');
        const meta = Object.fromEntries(exportUrvalRader(u, 18).filter(r=>r.length>1));
        if(meta['Riktning'] !== 'Avgår mot Sverige') throw new Error('riktning ' + meta['Riktning']);
        if(meta['Period'] !== '2026-12-08 – 2026-12-10') throw new Error('period ' + meta['Period']);
        if(meta['Ankomsthamn'] !== 'Trelleborg' || meta['Antal avgångar'] !== 18) throw new Error('filter/antal');
        if(!/Alla utom kortlinjer/.test(meta['Rederier'])) throw new Error('rederier ' + meta['Rederier']);
        if(exportFilnamn(u) !== 'farjor_mot-sverige_2026-12-08_till_2026-12-10.xlsx') throw new Error('filnamn ' + exportFilnamn(u));
        ''')
        self.assertEqual(result.returncode, 0, result.stderr)


class FrontendInstalldTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Node.js required')
    def test_status_url_och_export(self):
        result = kör_js('''
        for(const s of ['Inställd','CANCELLED','Cancelled','Aflyst']) if(radStatus({status:s}) !== 'installd') throw new Error('inställd ' + s);
        if(radStatus({status:'Försenad'}) !== 'forsenad' || radStatus({status:'Delayed'}) !== 'forsenad') throw new Error('försenad');
        for(const s of ['', 'Arrived', 'Departed', 'TALLIED']) if(radStatus({status:s}) !== '') throw new Error('ska sakna etikett: ' + s);
        const u = läsUrvalFrånUrl('?installda=0', '2026-12-08');
        if(!u.döljInställda) throw new Error('installda=0 ska dölja');
        if(urvalTillSökdel(u, '2026-12-08') !== '?installda=0') throw new Error('adress ' + urvalTillSökdel(u, '2026-12-08'));
        if(läsUrvalFrånUrl('', '2026-12-08').döljInställda) throw new Error('standard ska visa inställda');
        DATA = {meta:{}};
        const eu = nyttUrval(); eu.från = eu.till = '2026-12-08';
        const meta = Object.fromEntries(exportUrvalRader(eu, 3).filter(r=>r.length>1));
        if(!/^Visas/.test(meta['Inställda avgångar'])) throw new Error('export ' + meta['Inställda avgångar']);
        const rad = bygRad({rederi:'Color Line', avghamn:'Strömstad', ankhamn:'Sandefjord', avgtid:'13:30', anktid:'16:00', status:'Inställd'}, 'Color Line', '', new Date(2026,11,31));
        if(rad._status !== 'installd') throw new Error('bygRad saknar status');
        ''')
        self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipUnless(shutil.which('node'), 'Node.js required')
    def test_inställd_rad_är_överstruken_med_etikett(self):
        result = kör_js('''
        const skapad = [];
        globalThis.document = {createElement:()=>{const el={innerHTML:'', klasser:new Set(), classList:{add:c=>el.klasser.add(c)}}; skapad.push(el); return el;}};
        const rad = {rederi:'Finnlines', avghamn:'Malmö', ankhamn:'Travemünde', avgtid:'22:00', anktid:'07:00', avVdag:'ONS', ankVdag:'TOR',
                     fartyg:'', överfart:'9 h', _fetKolumn:'avg', _riktning:'utgaende', _status:'installd', status:'Inställd', anm:'Finnlines tidtabellsändring: No departures.'};
        const tr = bygTr(rad);
        if(!tr.klasser.has('rad-installd')) throw new Error('klass saknas');
        if(!/status-etikett status-installd">Inställd</.test(tr.innerHTML)) throw new Error('etikett saknas');
        const vanlig = bygTr(Object.assign({}, rad, {_status:'', status:''}));
        if(vanlig.klasser.has('rad-installd') || /status-etikett/.test(vanlig.innerHTML)) throw new Error('vanlig rad fick inställd-markering');
        const sen = bygTr(Object.assign({}, rad, {_status:'forsenad', status:'Försenad'}));
        if(sen.klasser.has('rad-installd') || !/status-forsenad">Försenad</.test(sen.innerHTML)) throw new Error('försenad');
        ''')
        self.assertEqual(result.returncode, 0, result.stderr)


class HamnkodTests(unittest.TestCase):
    def test_alla_registrerade_hamnar_har_kod(self):
        import re
        from route_registry import ACTIVE_ROUTES
        html = (Path(__file__).resolve().parents[1] / 'index.html').read_text()
        block = html[html.index('const HAMN_KODER = {'):html.index('const HAMN_TZ')]
        koder = dict(re.findall(r"'([^']+)':'([A-Z]+)'", block))
        hamnar = {p for route in ACTIVE_ROUTES for p in (route.avghamn, route.ankhamn)}
        self.assertEqual(sorted(h for h in hamnar if h not in koder), [])
