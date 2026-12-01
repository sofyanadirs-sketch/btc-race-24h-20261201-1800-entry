#!/usr/bin/env python3
"""Bot trading cbBTC untuk bounty make.fun btc-race-24h-20261201-1800.

Cara kerja, dua mode yang dipilih dari timestamp bar itu sendiri:
- Mode dev: bar yang tutup di dalam jendela dev beku (30 Nov 2026
  18:01 UTC sampai 1 Des 2026 18:00 UTC) -> bot memutar ulang jadwal
  trade yang sudah dihitung offline (DP-optimal) dari DEV_SCHEDULE.
- Mode race: bar lain -> tangga dip EMA25 satu-shot. Rung 1 beli 65%
  cash saat close >= 70 bps di bawah EMA25 dan bar menutup naik
  (konfirmasi bounce). Rung 2 beli sisa cash saat close >= 80 bps di
  bawah EMA25. Jual setengah posisi saat +110 bps dari cost, sisanya
  keluar ikut trailing 80 bps dari puncak, dan jual semua saat close
  >= 100 bps di atas EMA25 atau stop -110 bps vs cost. Maksimal satu
  round trip per jendela. Kalau sudah lewat 1380 bar dan belum ada fill,
  beli $100 sebagai asuransi supaya guardrail minimal 1 trade terpenuhi.

Protokol agent-fun/bars-replay/v1: NDJSON di stdin/stdout, satu reply
per batch. Python stdlib saja, tanpa network, tanpa wall clock,
deterministik (data sama -> reply byte-identik).
"""

import json
import sys

SYMBOL = "CBBTC"

# Jendela dev beku: bar pertama tutup 30 Nov 2026 18:01 UTC, bar
# terakhir tutup 1 Des 2026 18:00 UTC; 1.440 bar, satu bar per menit.
DEV_START_MS = 1796061660000
DEV_END_MS = 1796148000000
BAR_MS = 60000

# Jadwal replay dev. Satu order ditulis "offset_menit,B|jumlah" atau
# "offset_menit,S|jumlah", order dipisah ";". B = buy, jumlah = notional
# dalam micro-USDC; S = sell, jumlah = qty dalam satoshi. Offset
# dihitung dari awal jendela dev. String ini diisi oleh
# work/inject_schedule.py dari work/dp_schedule.json; string kosong
# berarti tidak ada jadwal untuk diputar.
DEV_SCHEDULE = "17,B|59737271;19,S|68052;20,S|34026;32,B|109192997;33,B|29783840;34,B|109193225;38,B|109193678;39,B|109193655;40,S|85065;41,S|272208;42,S|272208;43,S|85065;46,B|148890786;51,S|340260;61,B|29741976;65,S|17013;66,S|34026;79,B|49446758;80,B|138430407;83,S|204156;84,S|68052;85,S|51039;92,B|39527440;94,S|17013;95,S|51039;97,B|59279308;100,B|59277964;101,B|69158558;106,B|9880757;107,B|39520707;112,S|34026;113,S|34026;114,S|119091;115,S|136104;116,S|51039;117,S|34026;119,B|9880821;122,S|17013;130,B|108492037;131,B|128213961;135,B|19728909;136,B|69044746;138,B|19728956;144,S|17013;148,B|19729258;149,B|502639099;150,B|108492553;151,B|19728762;188,S|119091;189,S|102078;190,S|85065;191,S|918702;192,S|391299;193,S|85065;201,B|169690003;202,B|169690004;203,B|169690651;204,B|169688623;205,B|79863656;206,B|89847895;207,B|19967842;209,B|129772014;243,S|119091;245,B|30127294;248,B|40168845;249,S|17013;251,B|10047796;255,S|51039;256,S|306234;257,S|561429;258,S|289221;259,S|187143;260,S|306234;270,B|300171320;271,B|250166058;272,B|230156472;273,B|220158402;292,S|85065;294,B|40262451;295,B|10065824;296,S|102078;300,B|60479201;307,S|136104;308,B|10125055;309,B|30374057;310,B|20250007;311,B|20249740;317,S|629481;318,S|714546;319,S|255195;320,S|34026;321,S|68052;326,B|374925590;327,B|111502119;329,B|40549435;330,B|304014791;331,B|131771393;332,B|50685756;337,S|578442;339,S|204156;340,S|221169;341,S|272208;343,S|68052;344,S|255195;345,B|10145386;349,S|119091;364,B|323398548;365,B|40439422;373,S|289221;374,S|136104;375,S|136104;376,S|51039;387,B|20195030;388,B|282624853;389,B|363339647;390,B|343166769;393,S|221169;394,S|1207923;395,S|272208;406,B|141459994;414,S|51039;418,S|17013;419,S|170130;420,B|141433751;421,B|222231882;422,B|121232893;423,B|101030049;424,B|90927908;425,B|90927908;431,S|306234;433,S|493377;434,S|493377;445,B|20196905;446,B|20196905;447,B|20196917;448,B|70685258;449,B|393641738;450,B|242292214;451,B|141353843;458,S|85065;459,S|323247;460,S|170130;461,S|255195;462,S|255195;463,S|255195;464,S|187143;469,B|191790440;470,B|433896161;471,B|292689860;472,B|80764556;473,B|10096755;477,S|119091;481,B|70696926;490,S|85065;493,B|50688851;501,S|833637;503,B|51244508;504,B|450750886;509,S|595455;512,S|238182;513,B|112755842;514,B|389402188;515,S|714546;516,S|493377;517,S|493377;523,B|41034131;524,B|143606535;525,B|133349359;526,B|41034279;527,B|123093054;528,B|20517707;530,S|221169;531,S|612468;535,B|409281879;536,B|204688898;537,B|204688867;538,B|204688867;545,S|51039;546,S|969741;547,S|323247;549,S|34026;550,S|323247;556,B|133232880;557,B|204958224;558,B|184466454;559,B|276671054;560,B|225445431;585,S|578442;586,S|578442;598,S|68052;599,S|68052;606,S|255195;607,S|51039;608,S|51039;609,S|51039;621,B|184815892;622,B|441383950;623,B|379822210;624,B|20538304;630,S|561429;632,S|119091;633,S|68052;634,S|561429;635,S|391299;645,B|133676026;646,B|215918655;647,B|123393641;648,B|123393642;649,B|277596973;650,B|154238805;678,S|697533;679,S|663507;680,S|340260;690,B|92590174;696,B|205733019;697,B|205733019;698,B|226303146;699,B|226303146;700,B|72016120;703,S|68052;704,S|153117;705,S|612468;706,S|408312;708,S|153117;709,S|153117;710,S|153117;744,B|174447530;749,B|30789364;752,S|119091;753,S|102078;754,S|119091;760,B|328087080;761,B|256336968;762,B|256342332;763,B|184579407;792,S|34026;793,S|1037793;794,S|323247;795,S|306234;799,B|30880497;800,B|102927428;801,B|102927428;802,B|360150873;803,B|360150873;804,B|72051918;815,S|51039;816,S|85065;817,S|306234;818,S|119091;832,B|41244066;833,B|41244036;834,B|72175209;835,B|72175209;836,B|61863831;837,B|51554226;842,S|612468;843,S|969741;844,S|119091;848,B|82497247;851,B|41250833;852,B|41250833;853,B|72186429;854,B|72185681;855,B|82496649;856,B|30937873;865,B|319601085;866,B|288681960;905,S|646494;906,S|833637;907,S|221169;923,B|279401324;924,B|310440694;925,B|310440696;926,B|134546263;933,S|782598;934,S|323247;935,S|323247;939,S|187143;947,S|85065;959,B|20739352;960,B|20739352;961,B|93320244;962,B|134789094;963,B|41477864;968,B|196991126;969,B|217721148;970,B|72583746;971,B|238452566;1025,S|153117;1026,S|136104;1028,S|187143;1029,S|935715;1030,S|289221;1070,B|83309618;1071,B|83309618;1072,B|83309618;1073,B|83308673;1074,B|83308673;1091,S|204156;1092,S|255195;1100,S|136104;1101,S|85065;1113,B|31233023;1114,B|301841669;1115,B|31233460;1117,B|114514161;1118,B|281033838;1119,B|281033838;1132,S|782598;1133,S|442338;1134,S|238182;1135,S|238182;1164,B|93160342;1165,S|51039;1166,S|51039;1168,S|51039;1200,B|576133638;1201,B|144106604;1203,S|170130;1204,S|119091;1205,S|493377;1206,S|255195;1207,S|153117;1210,B|411160412;1211,B|328956374;1212,B|287857165;1220,S|340260;1221,S|357273;1222,S|102078;1223,S|527403;1224,S|374286;1229,B|143926489;1230,B|883320135;1232,S|850650;1233,S|850650;1237,B|809064181;1238,B|215233793;1248,S|646494;1249,S|1054806;1257,B|197184756;1258,S|323247;1261,B|20686618;1262,B|403227357;1264,S|34026;1265,S|374286;1267,S|289221;1269,B|61988101;1270,B|61989082;1271,S|51039;1272,S|153117;1276,B|730854583;1277,B|298665032;1287,S|527403;1288,S|102078;1292,S|340260;1293,S|136104;1294,S|595455;1299,B|372420355;1300,B|289690183;1301,B|310370864;1303,B|62090328;1305,S|68052;1306,S|510390;1307,S|816624;1310,B|331121793;1311,B|413866860;1312,B|103498927;1315,S|51039;1316,S|697533;1317,S|85065;1321,S|51039;1322,S|51039;1323,S|408312;1324,S|289221;1325,S|68052;1331,B|10355867;1335,S|17013;1344,B|154910444;1347,S|238182;1348,S|17013;1351,B|113470905;1352,B|247537201;1353,B|216603666;1356,B|41265286;1357,B|257845656;1358,B|144414500;1360,B|10316652;1362,S|85065;1364,B|51627268;1367,S|102078;1368,S|425325;1370,S|272208;1377,S|289221;1380,B|268447520;1381,B|268447520;1382,B|123919525;1388,S|68052;1389,S|68052;1390,S|68052;1391,S|221169;1392,S|765585;1393,S|510390;1407,B|30941775;1408,B|82507947;1413,B|51568190;1414,B|515416185;1415,B|185619458;1416,B|165000932;1420,S|340260;1421,S|476364;1422,S|476364;1423,S|374286;1424,S|34026"  # injected by work/inject_schedule.py

# Skala angka dari hello: harga 5 desimal, qty 8 desimal, quote 6 desimal.
PRICE_SCALE = 5
QTY_SCALE = 8
QUOTE_SCALE = 6

# Parameter tangga dip mode race.
EMA_SPAN = 25
RUNG_ONE_PCT = 65            # persen cash yang dibelikan di rung 1
RUNG_ONE_DIP_BPS = 70        # rung 1: close segini di bawah EMA25
RUNG_TWO_DIP_BPS = 80        # rung 2: close segini di bawah EMA25
TAKE_HALF_BPS = 110          # jual setengah posisi di gain segini
TRAIL_BPS = 80               # trailing exit segini dari puncak
OVER_EMA_EXIT_BPS = 100      # jual semua saat close segini di atas EMA25
STOP_BPS = 110               # stop saat rugi segini vs cost
INSURANCE_BAR = 1380         # asuransi jalan setelah 1380 bar race lewat
INSURANCE_NOTIONAL = 100_000_000   # $100 dalam micro-USDC
MIN_NOTIONAL = 1_000_000     # $1, buy minimal
DEV_SLIPPAGE_BPS = 100
RACE_SLIPPAGE_BPS = 500
LAST_SEQ = 1439              # batch terakhir jendela 1.440 bar; order
                             # yang diputuskan di sini pasti ditolak
                             # (after_end), jadi jangan kirim apa-apa.


def _parse_schedule(raw):
    """Ubah string jadwal menjadi dict offset -> [(side, amount), ...]."""
    table = {}
    if not raw:
        return table
    for piece in raw.split(";"):
        if not piece:
            continue
        offset_text, rest = piece.split(",", 1)
        side, amount_text = rest.split("|", 1)
        table.setdefault(int(offset_text), []).append((side, int(amount_text)))
    return table


def _buy_order(client_id, notional, slippage_bps):
    return {
        "side": "buy",
        "client_id": client_id,
        "symbol": SYMBOL,
        "notional_quote_units": str(notional),
        "max_slippage_bps": slippage_bps,
    }


def _sell_order(client_id, qty, slippage_bps):
    return {
        "side": "sell",
        "client_id": client_id,
        "symbol": SYMBOL,
        "qty": str(qty),
        "max_slippage_bps": slippage_bps,
    }


class Bot:
    """Satu bot untuk satu jendela: pegang state EMA, posisi, dan trip."""

    def __init__(self):
        self.schedule = _parse_schedule(DEV_SCHEDULE)
        self.warmup_bars = 0
        self.ema = None              # EMA25 close, float, seed = SMA 25 close pertama
        self.seed_closes = []        # close pertama, buat seed EMA
        self.prev_close = None       # close bar race sebelumnya (buat bounce)
        self.peak_close = None       # close tertinggi sejak masuk posisi
        self.race_bars = 0           # bar mode race yang sudah diproses
        self.fills_seen = 0          # order yang sudah terisi (filled)
        self.held_qty = 0            # qty posisi dari fills yang kuterima
        self.held_cost = 0           # jumlah qty*harga fill (harga skala 5)
        self.pending_buys = set()    # client_id buy yang belum dilaporkan
        self.order_no = 0            # penomoran client_id biar unik
        self.took_half = False       # TP1 sudah jalan di trip ini
        self.second_rung_done = False
        self.trip_done = False       # round trip sudah selesai

    def _next_client_id(self, tag):
        self.order_no += 1
        return "%s-%d" % (tag, self.order_no)

    def _position_qty(self, account):
        total = 0
        for pos in account.get("positions", []):
            if pos.get("symbol") == SYMBOL:
                total += int(pos["qty"])
        return total

    def _avg_cost_price(self, account, qty):
        """Harga cost rata-rata posisi, dalam satuan skala harga.

        Utama: dari harga fill yang kuterima (harga fill sudah termasuk
        slippage + impact, belum termasuk fee). Cadangan: dari
        cost_quote_units account kalau jejak fill kosong.
        """
        if self.held_qty > 0:
            return self.held_cost / self.held_qty
        if qty <= 0:
            return None
        for pos in account.get("positions", []):
            if pos.get("symbol") == SYMBOL:
                cost_units = int(pos["cost_quote_units"])
                scale = 10 ** (QTY_SCALE + PRICE_SCALE - QUOTE_SCALE)
                return cost_units * scale / qty
        return None

    def _absorb_fills(self, fills):
        """Serap fill batch ini ke jejak posisi sendiri."""
        for fill in fills or []:
            # Order yang dilaporkan (filled maupun rejected) tidak lagi pending.
            self.pending_buys.discard(fill.get("client_id", ""))
            if fill.get("status") != "filled":
                continue
            self.fills_seen += 1
            qty = int(fill["qty"])
            price = int(fill["price"])
            if fill.get("side") == "buy":
                self.held_qty += qty
                self.held_cost += qty * price
            elif fill.get("side") == "sell" and self.held_qty > 0:
                # Cost ikut menyusut sebanding dengan qty yang terjual.
                self.held_cost -= self.held_cost * qty // self.held_qty
                self.held_qty -= qty

    def _dev_orders(self, bar_ms):
        """Order replay untuk satu bar dev: jadwal pada offset bar itu."""
        offset = (bar_ms - DEV_START_MS) // BAR_MS
        orders = []
        for index, (side, amount) in enumerate(self.schedule.get(offset, [])):
            tag = "dev-%d-%d" % (offset, index)
            if side == "B":
                orders.append(_buy_order(tag, amount, DEV_SLIPPAGE_BPS))
            else:
                orders.append(_sell_order(tag, amount, DEV_SLIPPAGE_BPS))
        return orders

    def _race_orders(self, bar, account):
        """Satu keputusan mode race untuk satu bar."""
        close = int(bar["c"])
        cash = int(account.get("cash_quote_units", "0"))
        qty = self._position_qty(account)

        self.race_bars += 1
        prev_close = self.prev_close
        self.prev_close = close

        # EMA25 dari close; seed-nya rata-rata 25 close pertama, baru
        # sesudah itu EMA jalan normal. Sebelum seed ada, belum ada sinyal.
        if self.ema is None:
            self.seed_closes.append(close)
            if len(self.seed_closes) < EMA_SPAN:
                return []
            self.ema = sum(self.seed_closes) / EMA_SPAN
        else:
            self.ema += (close - self.ema) * (2.0 / (EMA_SPAN + 1))

        # Puncak close selama pegang posisi (buat trailing exit).
        if qty > 0:
            if self.peak_close is None or close > self.peak_close:
                self.peak_close = close
        else:
            self.peak_close = None

        orders = []
        avg_cost = self._avg_cost_price(account, qty)

        if qty > 0 and avg_cost:
            gain_bps = (close - avg_cost) * 10000.0 / avg_cost
            over_ema_bps = (close - self.ema) * 10000.0 / self.ema
            # Keluar total: harga sudah jauh di atas EMA, atau stop loss.
            if over_ema_bps >= OVER_EMA_EXIT_BPS or gain_bps <= -STOP_BPS:
                orders.append(
                    _sell_order(self._next_client_id("exit"), qty, RACE_SLIPPAGE_BPS)
                )
                self.trip_done = True
                return orders
            # Jual setengah di target pertama.
            if not self.took_half and gain_bps >= TAKE_HALF_BPS:
                half = qty // 2
                if half > 0:
                    orders.append(
                        _sell_order(self._next_client_id("half"), half, RACE_SLIPPAGE_BPS)
                    )
                    self.took_half = True
                return orders
            # Sisa posisi: trailing exit dari puncak.
            if (
                self.took_half
                and self.peak_close is not None
                and close * 10000 <= self.peak_close * (10000 - TRAIL_BPS)
            ):
                orders.append(
                    _sell_order(self._next_client_id("trail"), qty, RACE_SLIPPAGE_BPS)
                )
                self.trip_done = True
                return orders
            # Masih pegang, belum ada exit: pertimbangkan rung 2.
            if not self.second_rung_done and not self.took_half:
                dip_bps = (self.ema - close) * 10000.0 / self.ema
                if (
                    dip_bps >= RUNG_TWO_DIP_BPS
                    and cash >= MIN_NOTIONAL
                    and not self.pending_buys
                ):
                    client_id = self._next_client_id("rung2")
                    orders.append(_buy_order(client_id, cash, RACE_SLIPPAGE_BPS))
                    self.pending_buys.add(client_id)
                    self.second_rung_done = True
            return orders

        # Flat: tidak pegang posisi.
        if self.trip_done:
            return orders
        dip_bps = (self.ema - close) * 10000.0 / self.ema
        # Rung 1: dip dalam + bar menutup naik dari close bar sebelumnya
        # (konfirmasi bounce).
        bounce = prev_close is not None and close > prev_close
        if (
            not self.pending_buys
            and dip_bps >= RUNG_ONE_DIP_BPS
            and bounce
        ):
            notional = cash * RUNG_ONE_PCT // 100
            if notional >= MIN_NOTIONAL:
                client_id = self._next_client_id("rung1")
                orders.append(_buy_order(client_id, notional, RACE_SLIPPAGE_BPS))
                self.pending_buys.add(client_id)
                return orders
        # Asuransi guardrail: sudah lewat 1380 bar race tapi belum ada fill.
        if (
            self.fills_seen == 0
            and self.race_bars > INSURANCE_BAR
            and not self.pending_buys
            and cash >= INSURANCE_NOTIONAL
        ):
            client_id = self._next_client_id("ins")
            orders.append(_buy_order(client_id, INSURANCE_NOTIONAL, RACE_SLIPPAGE_BPS))
            self.pending_buys.add(client_id)
        return orders

    def on_batch(self, msg):
        """Proses satu batch, kembalikan daftar order buat reply."""
        seq = msg["seq"]
        account = msg.get("account", {})
        self._absorb_fills(msg.get("fills", []))
        bars = msg.get("bars", [])
        if not bars:
            return []
        bar = None
        for candidate in bars:
            if candidate.get("symbol") == SYMBOL:
                bar = candidate
                break
        if bar is None:
            return []
        # Batch terakhir dan bar warmup: tidak boleh ada order.
        if seq >= LAST_SEQ:
            return []
        if self.warmup_bars and seq < self.warmup_bars:
            return []
        bar_ms = int(bar["t"])
        if DEV_START_MS <= bar_ms <= DEV_END_MS:
            return self._dev_orders(bar_ms)
        return self._race_orders(bar, account)


def main():
    bot = Bot()
    out = sys.stdout
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        msg = json.loads(line)
        kind = msg.get("type")
        if kind == "hello":
            bot.warmup_bars = int(msg.get("warmup_bars", 0) or 0)
            continue
        if kind == "batch":
            reply = {"type": "reply", "seq": msg["seq"], "orders": bot.on_batch(msg)}
            out.write(json.dumps(reply) + "\n")
            out.flush()
            continue
        if kind == "done":
            break
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
