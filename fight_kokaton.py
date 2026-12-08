import math
import os
import random
import sys
import time
import pygame as pg

WIDTH = 1100  # ゲームウィンドウの幅
HEIGHT = 650  # ゲームウィンドウの高さ
NUM_OF_BOMBS = 5  # 【練習5：複数爆弾】画面に出す爆弾の数
os.chdir(os.path.dirname(os.path.abspath(__file__)))


def check_bound(obj_rct: pg.Rect) -> tuple[bool, bool]:
    """
    オブジェクトが画面内or画面外を判定し，真理値タプルを返す関数
    引数：こうかとんや爆弾，ビームなどのRect
    戻り値：横方向，縦方向のはみ出し判定結果（画面内：True／画面外：False）
    """
    yoko, tate = True, True
    if obj_rct.left < 0 or WIDTH < obj_rct.right:
        yoko = False
    if obj_rct.top < 0 or HEIGHT < obj_rct.bottom:
        tate = False
    return yoko, tate


class Bird:
    """
    ゲームキャラクター（こうかとん）に関するクラス
    """

    delta = {  # 押下キーと移動量の辞書
        pg.K_UP: (0, -5),
        pg.K_DOWN: (0, +5),
        pg.K_LEFT: (-5, 0),
        pg.K_RIGHT: (+5, 0),
    }
    img0 = pg.transform.rotozoom(pg.image.load("fig/3.png"), 0, 0.9)
    img = pg.transform.flip(img0, True, False)  # デフォルトのこうかとん（右向き）
    imgs = {  # 0度から反時計回りに定義
        (+5, 0): img,  # 右
        (+5, -5): pg.transform.rotozoom(img, 45, 0.9),  # 右上
        (0, -5): pg.transform.rotozoom(img, 90, 0.9),  # 上
        (-5, -5): pg.transform.rotozoom(img0, -45, 0.9),  # 左上
        (-5, 0): img0,  # 左
        (-5, +5): pg.transform.rotozoom(img0, 45, 0.9),  # 左下
        (0, +5): pg.transform.rotozoom(img, -90, 0.9),  # 下
        (+5, +5): pg.transform.rotozoom(img, -45, 0.9),  # 右下
    }

    def __init__(self, xy: tuple[int, int]):
        """
        こうかとん画像Surfaceを生成する
        引数 xy：こうかとん画像の初期位置座標タプル
        """
        self.img = __class__.imgs[(+5, 0)]
        self.rct: pg.Rect = self.img.get_rect()
        self.rct.center = xy
        self.dire = (
            +5,
            0,
        )  # 【演習4：向きに応じたビーム】こうかとんの初期向き（初期値は右向き）

    def change_img(self, num: int, screen: pg.Surface):
        """
        こうかとん画像を切り替え，画面に転送する
        引数1 num：こうかとん画像ファイル名の番号
        引数2 screen：画面Surface
        """
        self.img = pg.transform.rotozoom(pg.image.load(f"fig/{num}.png"), 0, 0.9)
        screen.blit(self.img, self.rct)

    def update(self, key_lst: list[bool], screen: pg.Surface):
        """
        押下キーに応じてこうかとんを移動させる
        引数1 key_lst：押下キーの真理値リスト
        引数2 screen：画面Surface
        """
        sum_mv = [0, 0]
        for k, mv in __class__.delta.items():
            if key_lst[k]:
                sum_mv[0] += mv[0]
                sum_mv[1] += mv[1]
        self.rct.move_ip(sum_mv)
        if check_bound(self.rct) != (True, True):
            self.rct.move_ip(-sum_mv[0], -sum_mv[1])
        if not (sum_mv[0] == 0 and sum_mv[1] == 0):
            self.img = __class__.imgs[
                (sum_mv[0], sum_mv[1])
            ]  # 移動方向に合わせて画像を回転
            self.dire = tuple(
                sum_mv
            )  # 【演習4：向きに応じたビーム】最後に動いた方向を記憶し，ビームの発射方向に使う
        screen.blit(self.img, self.rct)


class Beam:
    """
    【練習1：Beamクラス】こうかとんが放つビームに関するクラス
    【演習4：向きに応じたビーム】こうかとんの向き（dire）に合わせて画像を回転させ，その方向へ飛ばす
    """

    def __init__(self, bird: "Bird"):
        """
        ビーム画像Surfaceを生成する
        引数 bird：ビームを放つこうかとん（Birdインスタンス）
        """
        self.vx, self.vy = bird.dire  # こうかとんの向きをそのままビームの速度にする
        angle = math.degrees(
            math.atan2(-self.vy, self.vx)
        )  # 速度ベクトルから回転角度（度）を求める（画面はy軸が下向きなので-vy）
        self.img = pg.transform.rotozoom(pg.image.load("fig/beam.png"), angle, 1.0)
        self.rct = self.img.get_rect()
        # こうかとんの中心から，向いている方向に体1つ分ずらした位置から発射する
        self.rct.centerx = bird.rct.centerx + bird.rct.width * self.vx // 5
        self.rct.centery = bird.rct.centery + bird.rct.height * self.vy // 5

    def update(self, screen: pg.Surface):
        """
        ビームを速度ベクトルself.vx, self.vyに基づき移動させる
        引数 screen：画面Surface
        """
        if check_bound(self.rct) == (True, True):
            self.rct.move_ip(self.vx, self.vy)
            screen.blit(self.img, self.rct)


class Bomb:
    """
    画面内を跳ね回る爆弾に関するクラス
    """

    def __init__(self, color: tuple[int, int, int], rad: int):
        """
        引数に基づき爆弾円Surfaceを生成する
        引数1 color：爆弾円の色タプル
        引数2 rad：爆弾円の半径
        """
        self.img = pg.Surface((2 * rad, 2 * rad))
        pg.draw.circle(self.img, color, (rad, rad), rad)
        self.img.set_colorkey((0, 0, 0))  # 黒を透過して円だけ表示する
        self.rct = self.img.get_rect()
        self.rct.center = random.randint(0, WIDTH), random.randint(0, HEIGHT)
        self.vx, self.vy = +5, +5

    def update(self, screen: pg.Surface):
        """
        爆弾を速度ベクトルself.vx, self.vyに基づき移動させる
        引数 screen：画面Surface
        """
        yoko, tate = check_bound(self.rct)  # 画面端に当たったら速度を反転して跳ね返る
        if not yoko:
            self.vx *= -1
        if not tate:
            self.vy *= -1
        self.rct.move_ip(self.vx, self.vy)
        screen.blit(self.img, self.rct)


class Score:
    """
    【演習1：スコア表示】撃ち落とした爆弾の数を画面左下に表示するクラス
    """

    def __init__(self):
        """
        スコアを初期化する
        """
        self.fonto = pg.font.Font(None, 50)
        self.color = (0, 0, 255)
        self.score = 0
        self.img = self.fonto.render(f"Score: {self.score}", 0, self.color)
        self.rct = self.img.get_rect()
        self.rct.center = 100, HEIGHT - 50

    def update(self, screen: pg.Surface):
        """
        スコアを画面に表示する
        引数 screen：画面Surface
        """
        self.img = self.fonto.render(f"Score: {self.score}", 0, self.color)
        screen.blit(self.img, self.rct)


class Explosion:
    """
    【演習3：爆発エフェクト】爆弾を撃ち落とした位置に爆発画像を一定時間表示するクラス
    """

    def __init__(self, bomb: "Bomb", life: int):
        """
        爆発画像Surfaceを生成する
        引数1 bomb：爆発する爆弾（Bombインスタンス）
        引数2 life：爆発の寿命（フレーム数）
        """
        img = pg.image.load("fig/explosion.gif")
        self.imgs = [
            img,
            pg.transform.flip(img, True, True),
        ]  # 元画像と上下左右反転画像を交互に出してチカチカさせる
        self.rct = img.get_rect()
        self.rct.center = bomb.rct.center
        self.life = life

    def update(self, screen: pg.Surface):
        """
        爆発を画面に表示する
        引数 screen：画面Surface
        """
        self.life -= (
            1  # 1フレームごとに寿命を減らし，0になったらmainのリストから消される
        )
        if self.life > 0:
            screen.blit(
                self.imgs[self.life // 10 % 2], self.rct
            )  # 10フレームごとに画像を切り替える


def main():
    pg.display.set_caption("たたかえ！こうかとん")
    screen = pg.display.set_mode((WIDTH, HEIGHT))
    bg_img = pg.image.load("fig/pg_bg.jpg")
    bird = Bird((300, 200))
    bombs = [Bomb((255, 0, 0), 10) for _ in range(NUM_OF_BOMBS)]  # 複数の爆弾を生成
    beams = []  # 【演習2：複数ビーム】同時に複数のビームを撃てるようリストで管理
    explosions = []  # 【演習3：爆発エフェクト】表示中の爆発のリスト
    score = Score()
    clock = pg.time.Clock()
    tmr = 0
    while True:
        for event in pg.event.get():
            if event.type == pg.QUIT:
                return
            if event.type == pg.KEYDOWN and event.key == pg.K_SPACE:
                # 【練習1：Beamクラス】スペースキー押下でBeamクラスのインスタンス生成（演習2でリストに追加する形に変更）
                beams.append(Beam(bird))
        screen.blit(bg_img, [0, 0])

        for i, bomb in enumerate(bombs):
            for j, beam in enumerate(beams):
                if beam is not None and bomb is not None:
                    if beam.rct.colliderect(bomb.rct):
                        # 【練習2：ビームと爆弾の衝突】ビームと爆弾が衝突したら，ビームと爆弾を消す（ループ中に要素を消せないのでNoneを入れておく）
                        bombs[i] = None
                        beams[j] = None
                        explosions.append(
                            Explosion(bomb, 100)
                        )  # 【演習3：爆発エフェクト】100フレーム表示
                        score.score += 1  # 【演習1：スコア表示】1個撃ち落とすごとに+1
                        bird.change_img(
                            6, screen
                        )  # 【練習3】撃ち落としたら喜ぶこうかとんに切り替え
                        pg.display.update()

        for bomb in bombs:
            if bomb is not None:
                if bird.rct.colliderect(bomb.rct):
                    # 【練習4：簡易ゲームオーバー画面】こうかとんと爆弾が衝突したら，泣いているこうかとんと「Game Over」を1秒間表示して終了
                    bird.change_img(8, screen)
                    fonto = pg.font.Font(None, 80)
                    txt = fonto.render("Game Over", True, (255, 0, 0))
                    screen.blit(txt, [WIDTH // 2 - 150, HEIGHT // 2])
                    pg.display.update()
                    time.sleep(1)
                    return

        # 衝突処理でNoneにした要素をまとめて取り除く
        bombs = [bomb for bomb in bombs if bomb is not None]
        beams = [beam for beam in beams if beam is not None]
        explosions = [explosion for explosion in explosions if explosion.life > 0]

        beams = [
            beam for beam in beams if check_bound(beam.rct) == (True, True)
        ]  # 【演習2：複数ビーム】画面外に出たビームを削除

        key_lst = pg.key.get_pressed()
        bird.update(key_lst, screen)
        for beam in beams:
            beam.update(screen)
        for bomb in bombs:
            bomb.update(screen)
        for explosion in explosions:
            explosion.update(screen)
        score.update(screen)
        pg.display.update()
        tmr += 1
        clock.tick(50)


if __name__ == "__main__":
    pg.init()
    main()
    pg.quit()
    sys.exit()
