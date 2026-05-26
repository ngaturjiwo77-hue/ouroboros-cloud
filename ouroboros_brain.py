import re, json, os, hashlib
from datetime import datetime
from pathlib import Path

class OuroborosBrain:
    def __init__(self, memory_file="brain_memory.json"):
        self.memory_file = memory_file
        self.rules = {}
        self.learned_patterns = []
        self.scan_history = []
        self.known_languages = set()
        self.error_log = []
        self.load_memory()
        self._bootstrap()

    def _bootstrap(self):
        """Belajar dari kode sendiri (self-awareness)"""
        my_code = Path(__file__).read_text()
        self.learn_from_scan(my_code, 'python')

    def load_memory(self):
        if os.path.exists(self.memory_file):
            try:
                with open(self.memory_file) as f:
                    d = json.load(f)
                    self.rules = d.get('rules', {})
                    self.learned_patterns = d.get('learned', [])
                    self.scan_history = d.get('history', [])
                    self.known_languages = set(d.get('languages', []))
                    self.error_log = d.get('errors', [])
            except:
                self._self_heal()

    def save_memory(self):
        try:
            with open(self.memory_file, 'w') as f:
                json.dump({
                    'rules': self.rules,
                    'learned': self.learned_patterns,
                    'history': self.scan_history[-500:],
                    'languages': list(self.known_languages),
                    'errors': self.error_log[-50:]
                }, f, indent=2)
        except:
            pass

    def _self_heal(self):
        """Fix diri sendiri kalau memori corrupt"""
        if os.path.exists(self.memory_file):
            os.rename(self.memory_file, self.memory_file + '.corrupt')
        self.rules = {}
        self.learned_patterns = []
        self.scan_history = []
        self.known_languages = set()
        self.error_log.append({
            'time': str(datetime.now()),
            'action': 'self_heal',
            'detail': 'Memory corrupt, reset to empty'
        })

    # ========== DETEKSI BAHASA OTOMATIS ==========
    def detect_language(self, code, filename=''):
        """Auto-deteksi bahasa dari kode + ekstensi"""
        ext = os.path.splitext(filename)[1].lower() if filename else ''

        ext_map = {
            '.py': 'python', '.php': 'php', '.js': 'javascript',
            '.ts': 'typescript', '.jsx': 'javascript', '.tsx': 'typescript',
            '.java': 'java', '.kt': 'kotlin', '.swift': 'swift',
            '.c': 'c', '.cpp': 'cpp', '.h': 'c', '.hpp': 'cpp',
            '.go': 'go', '.rs': 'rust', '.rb': 'ruby',
            '.sh': 'bash', '.bash': 'bash', '.zsh': 'bash',
            '.sql': 'sql', '.html': 'html', '.css': 'css',
            '.json': 'json', '.xml': 'xml', '.yaml': 'yaml', '.yml': 'yaml',
            '.toml': 'toml', '.ini': 'ini', '.cfg': 'ini',
            '.md': 'markdown', '.txt': 'text',
        }
        if ext in ext_map:
            lang = ext_map[ext]
            if lang in ('markdown', 'text', 'json', 'xml', 'yaml', 'toml', 'ini', 'css'):
                return 'skip'
            return lang

        # Deteksi dari isi kode
        patterns = {
            'python': [r'import\s+\w+', r'def\s+\w+\s*\(', r'class\s+\w+.*:', r'print\s*\(', r'from\s+\w+\s+import'],
            'php': [r'<\?php', r'\$\w+\s*=', r'function\s+\w+\s*\(', r'echo\s+'],
            'javascript': [r'const\s+\w+\s*=', r'let\s+\w+\s*=', r'function\s+\w+\s*\(', r'=>\s*\{', r'console\.log'],
            'java': [r'public\s+class', r'public\s+static\s+void', r'System\.out\.print'],
            'go': [r'package\s+\w+', r'func\s+\w+\s*\(', r'fmt\.Print'],
            'bash': [r'#!/bin/(bash|sh)', r'^echo\s+', r'\$\{?\w+\}?'],
            'sql': [r'SELECT\s+.*FROM', r'CREATE\s+TABLE', r'INSERT\s+INTO'],
            'rust': [r'fn\s+\w+\s*\(', r'let\s+mut\s+', r'println!\('],
        }

        scores = {}
        for lang, pats in patterns.items():
            score = 0
            for pat in pats:
                try:
                    if re.search(pat, code, re.IGNORECASE | re.MULTILINE):
                        score += 1
                except:
                    pass
            if score > 0:
                scores[lang] = score

        if scores:
            return max(scores, key=scores.get)
        return 'unknown'

    # ========== SCAN ==========
    def scan(self, code, language='auto', filename=''):
        if language == 'auto':
            language = self.detect_language(code, filename)

        self.known_languages.add(language)

        findings = []
        if language in self.rules:
            for pat, info in self.rules[language].items():
                try:
                    if re.search(pat, code):
                        findings.append({
                            'pattern': pat,
                            'description': info.get('desc', ''),
                            'confidence': info.get('confidence', 0),
                            'source': 'learned' if info.get('learned') else 'built-in'
                        })
                except Exception as e:
                    self._log_error('scan', str(e), pat)

        return findings

    # ========== BELAJAR DARI KODE ==========
    def learn_from_scan(self, code, language='auto', filename=''):
        if language == 'auto':
            language = self.detect_language(code, filename)

        self.known_languages.add(language)

        new_patterns = []

        # Ekstrak fungsi
        funcs = re.findall(r'([a-zA-Z_]\w*)\s*\(', code)

        # Ekstrak variable
        vars_found = re.findall(r'\$([a-zA-Z_]\w*)', code)

        # Ekstrak import/require
        imports = re.findall(r'(?:import|require|include|from)\s+[\'"](.+?)[\'"]', code)

        skip = {'if','for','while','function','class','return','echo','print',
                'var','let','const','def','import','from','elif','else','try',
                'except','raise','with','self','super','True','False','None',
                'and','or','not','set','get','list','dict','str','int','len',
                'range','append','pop','keys','values','items','join','split',
                'open','close','read','write','main','init','sizeof','typeof','com','specific','equal','scheme','filesystem','sandbox','org','net','http','www','github','example','test','sample'}

        for fn in funcs:
            if fn in skip: continue
            try:
                pat = re.escape(fn) + r'\s*\('
            except:
                continue
            if not self._exists(pat, language):
                new_patterns.append({'pattern': pat, 'func_name': fn, 'type': 'function'})

        # Belajar variable pattern
        for var in vars_found[:20]:
            try:
                pat = r'\$' + re.escape(var)
            except:
                continue
            if not self._exists(pat, language):
                new_patterns.append({'pattern': pat, 'func_name': f'${var}', 'type': 'variable'})

        if new_patterns:
            self._integrate(new_patterns, language)

        self.scan_history.append({
            'timestamp': str(datetime.now()),
            'language': language,
            'filename': filename,
            'code_hash': hashlib.md5(code.encode()).hexdigest()[:8],
            'code_snippet': code[:200],
            'new_patterns': len(new_patterns)
        })
        self.save_memory()
        return new_patterns

    def _exists(self, pat, lang):
        return lang in self.rules and pat in self.rules[lang]

    def _integrate(self, new_patterns, language):
        if language not in self.rules:
            self.rules[language] = {}

        seen = set()
        for p in new_patterns:
            if p['pattern'] in seen:
                continue
            seen.add(p['pattern'])
            desc = self._analyze(p['func_name'], p.get('type', 'function'))
            self.rules[language][p['pattern']] = {
                'desc': desc,
                'confidence': 60,
                'learned': True
            }
            self.learned_patterns.append({
                'pattern': p['pattern'],
                'language': language,
                'type': p.get('type', 'function'),
                'first_seen': str(datetime.now()),
                'usage_count': 1
            })

    def _analyze(self, name, ptype='function'):
        name_lower = name.lower().strip('$')

        danger_db = {
            'exec': 'Code execution', 'eval': 'Dynamic evaluation',
            'system': 'System command', 'shell_exec': 'Shell execution',
            'passthru': 'Command passthrough', 'popen': 'Process opening',
            'proc_open': 'Process execution', 'assert': 'Code assertion',
            'preg_replace': 'Regex code execution', 'create_function': 'Anonymous function',
            'include': 'File inclusion', 'require': 'File requirement',
            'fopen': 'File opening', 'file_get_contents': 'File reading',
            'unserialize': 'Deserialization', 'unlink': 'File deletion',
            'mysqli_query': 'SQL query', 'mysql_query': 'SQL query',
            'call_user_func': 'Callback execution', 'extract': 'Variable extraction',
            'subprocess': 'Subprocess module', '__import__': 'Dynamic import',
            'compile': 'Code compilation', 'document.write': 'DOM injection',
            'innerHTML': 'DOM injection', 'fetch': 'Network request',
            'XMLHttpRequest': 'AJAX request', 'WebSocket': 'WebSocket connection',
            'localStorage': 'Client storage', 'sessionStorage': 'Client storage',
            '_GET': 'GET superglobal', '_POST': 'POST superglobal',
            '_REQUEST': 'REQUEST superglobal', '_COOKIE': 'COOKIE superglobal',
            '_SERVER': 'SERVER superglobal', '_FILES': 'FILES superglobal',
        }

        for keyword, desc in danger_db.items():
            if keyword.lower() in name_lower:
                return f"[DANGER] {desc} -> {name}"

        return f"[LEARNED] {name} ({ptype})"

    # ========== BELAJAR DARI FOLDER ==========
    def learn_from_folder(self, folder):
        folder = os.path.expanduser(folder)
        if not os.path.exists(folder):
            return {'error': f'Folder tidak ditemukan: {folder}'}

        total_files = 0
        total_patterns = 0
        files_done = []

        for root, dirs, files in os.walk(folder):
            dirs[:] = [d for d in dirs if not d.startswith('.') and d not in
                       ('node_modules', '__pycache__', '.git', 'venv', 'env', 'dist', 'build')]

            for file in files:
                filepath = os.path.join(root, file)
                try:
                    with open(filepath, 'r', errors='ignore') as f:
                        code = f.read()

                    if len(code) > 100000 or len(code) < 10:
                        continue

                    lang = self.detect_language(code, file)
                    new = self.learn_from_scan(code, lang, file)

                    if new:
                        total_patterns += len(new)

                    total_files += 1
                    if total_files <= 10:
                        files_done.append(filepath)

                except:
                    pass

        self.save_memory()
        return {
            'folder': folder,
            'files_scanned': total_files,
            'new_patterns': total_patterns,
            'total_rules': self.get_brain_status()['total_rules'],
            'languages_known': list(self.known_languages),
            'sample_files': files_done
        }

    # ========== ANALISIS KONTEKS ==========
    def understand_code(self, code, language='auto', filename=''):
        if language == 'auto':
            language = self.detect_language(code, filename)

        result = {'inputs': [], 'sinks': [], 'flow': [], 'risk_score': 0, 'logic_patterns': []}

        # Deteksi input
        input_pats = [
            (r'\$_GET\[', 'GET'), (r'\$_POST\[', 'POST'),
            (r'\$_REQUEST\[', 'REQUEST'), (r'\$_COOKIE\[', 'Cookie'),
            (r'\$_SERVER\[', 'Server'), (r'\$_FILES\[', 'File upload'),
            (r'input\(', 'User input'), (r'request\.', 'HTTP request'),
            (r'readline', 'Line read'), (r'argv', 'CLI argument'),
            (r'environ', 'Environment'), (r'process\.env', 'Node env'),
        ]
        for pat, desc in input_pats:
            try:
                if re.search(pat, code):
                    result['inputs'].append({'type': desc, 'pattern': pat})
                    result['risk_score'] += 10
            except: pass

        # Deteksi sink
        sink_pats = [
            (r'eval\(', 'Code injection'), (r'system\(', 'Command injection'),
            (r'exec\(', 'Execution'), (r'query\(', 'SQL query'),
            (r'include\(', 'File inclusion'), (r'require\(', 'File requirement'),
            (r'popen\(', 'Process pipe'), (r'shell_exec\(', 'Shell execution'),
        ]
        for pat, desc in sink_pats:
            try:
                if re.search(pat, code):
                    result['sinks'].append({'type': desc, 'pattern': pat})
                    result['risk_score'] += 20
            except: pass

        # Deteksi logika
        logic_pats = {
            'loop': [r'for\s*\(', r'while\s*\(', r'\.forEach\(', r'\.map\('],
            'conditional': [r'if\s*\(', r'switch\s*\(', r'else\s+if'],
            'error_handling': [r'try\s*\{', r'catch\s*\(', r'except\s+'],
            'async': [r'async\s+', r'await\s+', r'Promise', r'\.then\('],
            'recursion': [r'function\s+(\w+).*\n.*\1\(', r'def\s+(\w+).*\n.*\1\('],
        }
        for logic_type, pats in logic_pats.items():
            for pat in pats:
                try:
                    if re.search(pat, code):
                        result['logic_patterns'].append(logic_type)
                        break
                except: pass

        # Flow analysis
        has_input = len(result['inputs']) > 0
        has_sink = len(result['sinks']) > 0
        has_sanitize = any(x in code.lower() for x in [
            'escape', 'sanitize', 'filter', 'htmlspecialchars',
            'strip_tags', 'quote', 'bind_param', 'intval',
            'real_escape', 'addslashes', 'htmlentities',
            'mysqli_real_escape_string', 'filter_var', 'filter_input'
        ])

        if has_input and has_sink and not has_sanitize:
            result['flow'].append({
                'type': 'UNSANITIZED_FLOW',
                'risk': 'HIGH',
                'desc': 'Input mengalir ke sink BERBAHAYA tanpa sanitasi!'
            })
            result['risk_score'] += 50
        elif has_input and has_sink and has_sanitize:
            result['flow'].append({
                'type': 'SANITIZED_FLOW',
                'risk': 'MEDIUM',
                'desc': 'Input ke sink dengan sanitasi terdeteksi'
            })
            result['risk_score'] += 20

        return result

    # ========== SCAN FILE ==========
    def scan_file(self, filepath):
        filepath = os.path.expanduser(filepath)
        if not os.path.exists(filepath):
            return {'error': f'File tidak ditemukan: {filepath}'}

        try:
            with open(filepath, 'rb') as f:
                raw = f.read()

            # Cek binary
            is_binary = b'\x00' in raw[:1000]

            if is_binary:
                return self._scan_binary(raw, filepath)
            else:
                try:
                    code = raw.decode('utf-8')
                except:
                    code = raw.decode('latin-1')

                lang = self.detect_language(code, os.path.basename(filepath))
                findings = self.scan(code, lang, os.path.basename(filepath))
                new_p = self.learn_from_scan(code, lang, os.path.basename(filepath))
                understanding = self.understand_code(code, lang, os.path.basename(filepath))

                return {
                    'file': filepath,
                    'type': 'text',
                    'language': lang,
                    'size': len(raw),
                    'findings': findings,
                    'new_patterns': new_p,
                    'understanding': understanding,
                    'brain_status': self.get_brain_status()
                }
        except Exception as e:
            return {'error': str(e), 'file': filepath}

    def _scan_binary(self, raw, filepath):
        """Scan file binary"""
        findings = []

        # Cek magic bytes
        magic = raw[:4].hex()
        magic_db = {
            '7f454c46': 'ELF executable',
            '4d5a': 'PE executable (Windows)',
            'cafebabe': 'Mach-O (macOS)',
            '504b0304': 'ZIP archive',
            '1f8b': 'GZip compressed',
            '89504e47': 'PNG image',
            'ffd8ff': 'JPEG image',
            '25504446': 'PDF document',
        }
        for magic_bytes, desc in magic_db.items():
            if magic.startswith(magic_bytes):
                findings.append({
                    'severity': 'INFO',
                    'category': 'File Type',
                    'description': f'Magic bytes: {desc}',
                    'evidence': magic
                })

        # Cek entropy (randomness -> possible encrypted/packed)
        entropy = self._calc_entropy(raw)
        if entropy > 7.5:
            findings.append({
                'severity': 'MEDIUM',
                'category': 'Packed/Encrypted',
                'description': f'High entropy ({entropy:.1f}/8) - possible packed/encrypted',
            })

        # Cek strings mencurigakan
        strings = re.findall(rb'[\x20-\x7e]{4,}', raw)
        sus_strings = [s.decode() for s in strings if any(
            x in s.lower() for x in [b'/bin/', b'/etc/', b'cmd', b'exec', b'shell',
                                      b'password', b'secret', b'token', b'api_key',
                                      b'192.168', b'10.0.', b'http://', b'https://']
        )][:20]

        for s in sus_strings[:10]:
            findings.append({
                'severity': 'LOW',
                'category': 'Suspicious String',
                'description': f'String mencurigakan: {s}',
                'evidence': s
            })

        return {
            'file': filepath,
            'type': 'binary',
            'size': len(raw),
            'entropy': round(entropy, 2),
            'magic': magic,
            'findings': findings,
            'suspicious_strings': sus_strings,
            'brain_status': self.get_brain_status()
        }

    def _calc_entropy(self, data):
        if not data: return 0
        import math
        from collections import Counter
        counts = Counter(data)
        length = len(data)
        entropy = 0.0
        for count in counts.values():
            p = count / length
            if p > 0:
                entropy -= p * math.log2(p)
        return round(min(entropy, 8.0), 2)

    # ========== SELF-IMPROVE ==========
    def self_improve(self):
        improved = []

        # Tingkatkan confidence rule yang sering muncul
        for lp in self.learned_patterns:
            if lp['usage_count'] >= 5:
                lang, pat = lp['language'], lp['pattern']
                if lang in self.rules and pat in self.rules[lang]:
                    old = self.rules[lang][pat]['confidence']
                    new = min(99, old + 10)
                    self.rules[lang][pat]['confidence'] = new
                    improved.append({'pattern': pat, 'confidence': f'{old} -> {new}'})

        # Hapus rule dengan confidence rendah
        for lang in list(self.rules.keys()):
            to_rm = [p for p, i in self.rules[lang].items() if i.get('confidence', 0) < 30]
            for p in to_rm:
                del self.rules[lang][p]
                improved.append({'pattern': p, 'action': 'removed (low confidence)'})

        self.save_memory()
        return improved

    # ========== ERROR LOG ==========
    def _log_error(self, source, error, detail=''):
        self.error_log.append({
            'time': str(datetime.now()),
            'source': source,
            'error': str(error)[:200],
            'detail': str(detail)[:200]
        })

    # ========== STATUS ==========
    def get_brain_status(self):
        total = sum(len(v) for v in self.rules.values())
        learned = len(self.learned_patterns)
        return {
            'total_rules': total,
            'learned_rules': learned,
            'builtin_rules': max(0, total - learned),
            'scan_count': len(self.scan_history),
            'languages': sorted(list(self.known_languages)),
            'language_count': len(self.known_languages),
            'last_scan': self.scan_history[-1]['timestamp'] if self.scan_history else None,
            'memory_kb': round(os.path.getsize(self.memory_file) / 1024, 2) if os.path.exists(self.memory_file) else 0,
            'errors_logged': len(self.error_log),
            'self_healed': any('self_heal' in e.get('action', '') for e in self.error_log)
        }
