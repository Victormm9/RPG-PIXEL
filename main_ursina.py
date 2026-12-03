from ursina import *
import random
import math
from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random
import math
app = Ursina()

# ==============================================================================
# DADOS DE CLASSES E CUSTOMIZAÇÃO
# ==============================================================================
CLASSES_INFO = {
    "Guerreiro": {
        "arma": "Espada de Aço",
        "hp_bonus": 50,
        "mp_bonus": 0,
        "magia": "Golpe Sísmico (Q)",
        "custo_mana": 20,
        "cor_tema": color.light_gray
    },
    "Arqueiro": {
        "arma": "Arco Longo",
        "hp_bonus": 20,
        "mp_bonus": 25,
        "magia": "Disparo Triplo (Q)",
        "custo_mana": 25,
        "cor_tema": color.lime
    },
    "Mago": {
        "arma": "Cajado Arcano",
        "hp_bonus": 0,
        "mp_bonus": 70,
        "magia": "Bola de Fogo (Q)",
        "custo_mana": 30,
        "cor_tema": color.cyan
    }
}

CATALOGO_ITENS = {
    "Espada de Aço": {"tipo": "arma", "classe": "Guerreiro", "dano": 30},
    "Arco Longo": {"tipo": "arma", "classe": "Arqueiro", "dano": 25},
    "Cajado Arcano": {"tipo": "arma", "classe": "Mago", "dano": 35},
    "Poção de Vida": {"tipo": "consumivel", "efeito": "hp", "valor": 50},
    "Poção de Mana": {"tipo": "consumivel", "efeito": "mp", "valor": 50},
}

# ==============================================================================
# SISTEMA DO JOGADOR E CUSTOMIZAÇÃO VISUAL
# ==============================================================================
class SistemaJogador:
    def __init__(self, controller):
        self.ctrl = controller
        self.nivel = 1
        self.xp = 0
        self.xp_proximo = 100
        self.classe = "Guerreiro"
        self.arma_equipada = "Espada de Aço"
        
        self.hp_max = 150
        self.hp = 150
        self.mp_max = 60
        self.mp = 60

        # Customização de Cores do Personagem (Visível em 3ª pessoa ou no menu)
        self.cor_roupa = color.rgb(50, 100, 200)
        self.cor_cabelo = color.rgb(80, 50, 20)

        self.inventario = [
            "Espada de Aço",
            "Arco Longo",
            "Cajado Arcano",
            "Poção de Vida",
            "Poção de Mana"
        ]

        # Arma visível na mão do jogador (primeira pessoa)
        self.modelo_mao = Entity(
            parent=camera,
            model='cube',
            color=color.gray,
            position=(0.45, -0.4, 0.7),
            scale=(0.12, 0.5, 0.12),
            rotation=(15, -20, 10)
        )

    def ganhar_xp(self, qtd):
        self.xp += qtd
        notificar(f"+{qtd} XP!")
        while self.xp >= self.xp_proximo:
            self.xp -= self.xp_proximo
            self.nivel += 1
            self.xp_proximo = int(self.xp_proximo * 1.4)
            self.recalcular_status(curar_tudo=True)
            notificar(f"SUBIU DE NÍVEL! Nível {self.nivel} alcançado!", color.gold)

    def recalcular_status(self, curar_tudo=False):
        info = CLASSES_INFO[self.classe]
        self.hp_max = 100 + (self.nivel * 20) + info["hp_bonus"]
        self.mp_max = 50 + (self.nivel * 15) + info["mp_bonus"]
        if curar_tudo:
            self.hp = self.hp_max
            self.mp = self.mp_max
        else:
            self.hp = min(self.hp, self.hp_max)
            self.mp = min(self.mp, self.mp_max)

    def trocar_classe(self, nova_classe):
        if nova_classe not in CLASSES_INFO:
            return
        self.classe = nova_classe
        arma_padrao = CLASSES_INFO[nova_classe]["arma"]
        self.equipar_arma(arma_padrao)
        self.recalcular_status(curar_tudo=False)
        notificar(f"Classe: {nova_classe} | Magia: {CLASSES_INFO[nova_classe]['magia']}", color.azure)

    def equipar_arma(self, nome_arma):
        dados = CATALOGO_ITENS.get(nome_arma)
        if not dados or dados["tipo"] != "arma":
            return
        self.arma_equipada = nome_arma
        self.classe = dados["classe"]
        
        # Altera visual da arma na mão conforme a classe
        if self.classe == "Guerreiro":
            self.modelo_mao.scale = (0.12, 0.6, 0.12)
            self.modelo_mao.color = color.light_gray
        elif self.classe == "Arqueiro":
            self.modelo_mao.scale = (0.08, 0.5, 0.25)
            self.modelo_mao.color = color.brown
        else:
            self.modelo_mao.scale = (0.1, 0.7, 0.1)
            self.modelo_mao.color = color.cyan

        self.recalcular_status(curar_tudo=False)
        notificar(f"Equipado: {nome_arma}")

    def usar_item(self, indice):
        if indice >= len(self.inventario):
            return
        item_nome = self.inventario[indice]
        dados = CATALOGO_ITENS[item_nome]
        if dados["tipo"] == "arma":
            self.equipar_arma(item_nome)
        elif dados["tipo"] == "consumivel":
            if dados["efeito"] == "hp":
                self.hp = min(self.hp_max, self.hp + dados["valor"])
                notificar(f"Usou {item_nome}: +{dados['valor']} HP", color.lime)
            elif dados["efeito"] == "mp":
                self.mp = min(self.mp_max, self.mp + dados["valor"])
                notificar(f"Usou {item_nome}: +{dados['valor']} Mana", color.cyan)
            self.inventario.pop(indice)
        hud.atualizar_inventario()

    def dano_atual(self):
        base = CATALOGO_ITENS[self.arma_equipada]["dano"]
        return int(base + (self.nivel - 1) * 6)

# ==============================================================================
# PROJÉTEIS E MAGIAS 3D
# ==============================================================================
projeteis_ativos = []

class Projetil(Entity):
    def __init__(self, pos, direcao, velocidade, dano, cor, escala=0.25, explosivo=False):
        super().__init__(
            model='sphere',
            position=pos,
            scale=escala,
            color=cor
        )
        self.direcao = direcao.normalized()
        self.velocidade = velocidade
        self.dano = dano
        self.explosivo = explosivo
        self.tempo_vida = 3.0
        projeteis_ativos.append(self)

    def atualizar(self):
        self.position += self.direcao * self.velocidade * time.dt
        self.tempo_vida -= time.dt
        if self.tempo_vida <= 0:
            self.destruir()
            return

        for ent in list(mundo.entidades_ativas):
            if hasattr(ent, 'eh_monstro') and distance(self.position, ent.position + Vec3(0, 0.8, 0)) < 1.5:
                if self.explosivo:
                    for alvo_area in list(mundo.entidades_ativas):
                        if hasattr(alvo_area, 'eh_monstro') and distance(self.position, alvo_area.position) < 5.0:
                            mundo.aplicar_dano_monstro(alvo_area, self.dano)
                else:
                    mundo.aplicar_dano_monstro(ent, self.dano)
                self.destruir()
                return

    def destruir(self):
        if self in projeteis_ativos:
            projeteis_ativos.remove(self)
        destroy(self)

# ==============================================================================
# GERENCIADOR DE MUNDO COM CORES VIVAS E ELEMENTOS
# ==============================================================================
class GerenciadorMundo:
    def __init__(self):
        self.modo = "REINO"
        self.andar_masmorra = 0
        self.entidades_ativas = []
        self.portal_masmorra = None
        self.portal_retorno = None

    def limpar_mundo(self):
        for ent in self.entidades_ativas:
            destroy(ent)
        self.entidades_ativas.clear()
        self.portal_masmorra = None
        self.portal_retorno = None

    def carregar_reino(self, ctrl_jogador):
        self.limpar_mundo()
        self.modo = "REINO"
        self.andar_masmorra = 0
        window.color = color.rgb(100, 180, 255) # Céu azul vivo

        # Terreno Principal com cor verde vibrante
        chao = Entity(
            model='plane',
            scale=(200, 1, 200),
            color=color.rgb(60, 180, 75),
            collider='box'
        )
        self.entidades_ativas.append(chao)

        # Estrada de pedra
        estrada = Entity(
            model='cube',
            position=(0, 0.02, 10),
            scale=(6, 0.05, 120),
            color=color.rgb(130, 120, 110)
        )
        self.entidades_ativas.append(estrada)

        # Castelo Central (composto por blocos geométricos coloridos)
        torre1 = Entity(model='cube', position=(-8, 4, -40), scale=(5, 8, 5), color=color.rgb(160, 160, 180), collider='box')
        torre2 = Entity(model='cube', position=(8, 4, -40), scale=(5, 8, 5), color=color.rgb(160, 160, 180), collider='box')
        muralha = Entity(model='cube', position=(0, 2.5, -40), scale=(14, 5, 4), color=color.rgb(140, 140, 160), collider='box')
        self.entidades_ativas.extend([torre1, torre2, muralha])

        # Floresta colorida (Árvores estilizadas)
        random.seed(42)
        for _ in range(40):
            rx = random.uniform(-80, 80)
            rz = random.uniform(-70, 70)
            if abs(rx) < 10: 
                continue
            tronco = Entity(model='cube', position=(rx, 1, rz), scale=(0.8, 2, 0.8), color=color.rgb(120, 70, 40), collider='box')
            folhagem = Entity(model='sphere', position=(rx, 2.8, rz), scale=(2.5, 2.5, 2.5), color=color.rgb(34, 139, 34))
            self.entidades_ativas.extend([tronco, folhagem])

        # Entrada da Caverna ao Norte
        caverna_fundo = Entity(model='cube', position=(0, 3, 65), scale=(10, 6, 4), color=color.rgb(50, 50, 60), collider='box')
        self.entidades_ativas.append(caverna_fundo)

        # Portal para a Masmorra
        self.portal_masmorra = Entity(
            model='cube',
            position=(0, 2, 63),
            scale=(3, 4, 1),
            color=color.rgb(180, 40, 220)
        )
        self.entidades_ativas.append(self.portal_masmorra)

        # Slimes selvagens no reino
        for pos_s in [(20, 0, 25), (-25, 0, 35), (30, 0, 45)]:
            self.spawnar_monstro(pos_s, nivel=1)

        ctrl_jogador.position = (0, 2, -15)
        notificar("Bem-vindo ao Reino! Vá até o portal roxo ao Norte para entrar na Masmorra.", color.gold)

    def carregar_andar_masmorra(self, ctrl_jogador, andar):
        self.limpar_mundo()
        self.modo = "MASMORRA"
        self.andar_masmorra = andar
        window.color = color.rgb(20, 15, 25)

        tam = 30
        chao = Entity(model='plane', scale=(tam, 1, tam), color=color.rgb(45, 40, 55), collider='box')
        self.entidades_ativas.append(chao)

        # Paredes da masmorra
        paredes = [
            ((0, 3, tam/2), (tam, 6, 1)),
            ((0, 3, -tam/2), (tam, 6, 1)),
            ((tam/2, 3, 0), (1, 6, tam)),
            ((-tam/2, 3, 0), (1, 6, tam)),
        ]
        for pos, esc in paredes:
            self.entidades_ativas.append(Entity(model='cube', position=pos, scale=esc, color=color.rgb(30, 25, 40), collider='box'))

        ctrl_jogador.position = (0, 1.5, -tam/2 + 3)

        # Portal Vermelho (Avançar Andar)
        self.portal_masmorra = Entity(model='cube', position=(0, 1.5, tam/2 - 3), scale=(2.5, 3, 1), color=color.red)
        self.entidades_ativas.append(self.portal_masmorra)

        # Portal Verde (Retornar ao Reino)
        self.portal_retorno = Entity(model='cube', position=(-tam/2 + 3, 1.5, -tam/2 + 3), scale=(2, 3, 1), color=color.green)
        self.entidades_ativas.append(self.portal_retorno)

        # Monstros na Masmorra
        qtd = 3 + andar
        for _ in range(qtd):
            rx = random.uniform(-10, 10)
            rz = random.uniform(-10, 10)
            self.spawnar_monstro((rx, 0, rz), nivel=andar)

        notificar(f"Masmorra — Andar -{andar}", color.orange)

    def spawnar_monstro(self, pos, nivel):
        mult = 1 + (nivel - 1) * 0.3
        # Slime colorido com cubo/esfera
        m = Entity(model='sphere', position=pos, scale=1.2, color=color.rgb(220, 50, 50), collider='box')
        m.eh_monstro = True
        m.nome = f"Monstro Nv.{nivel}"
        m.hp = int(40 * mult)
        m.dano = int(8 * mult)
        m.xp_recompensa = int(30 * mult)
        m.velocidade = 2.5
        m.cooldown_ataque = 0
        self.entidades_ativas.append(m)

    def aplicar_dano_monstro(self, monstro, dano):
        if not hasattr(monstro, 'hp'):
            return
        monstro.hp -= dano
        monstro.blink(color.white, duration=0.1)
        if monstro.hp <= 0:
            xp = monstro.xp_recompensa
            if monstro in self.entidades_ativas:
                self.entidades_ativas.remove(monstro)
            destroy(monstro)
            rpg.ganhar_xp(xp)

# ==============================================================================
# INTERFACE DE USUÁRIO (HUD, INVENTÁRIO E MENU DE CUSTOMIZAÇÃO)
# ==============================================================================
class InterfaceRPG:
    def __init__(self):
        self.txt_status = Text(position=(-0.86, 0.47), scale=1.1, color=color.white)
        self.txt_local = Text(position=(0.45, 0.47), scale=1.1, color=color.gold)
        self.txt_aviso = Text(position=(-0.45, 0.38), scale=1.05, color=color.yellow)
        self.txt_controles = Text(
            text="[1/2/3] Mudar Classe | [Click] Atacar | [Q] Magia | [I] Inventário | [C] Customizar",
            position=(-0.86, -0.46),
            scale=0.9,
            color=color.light_gray
        )

        # Painel de Inventário
        self.painel_inv = Entity(parent=camera.ui, enabled=False)
        Entity(parent=self.painel_inv, model='quad', scale=(0.6, 0.65), color=color.rgba(20, 20, 30, 240))
        Text(parent=self.painel_inv, text="INVENTÁRIO (Clique para usar/equipar)", position=(-0.25, 0.27), scale=1.1, color=color.gold)
        self.botoes_inv = []

        # Painel de Customização do Personagem
        self.painel_custom = Entity(parent=camera.ui, enabled=False)
        Entity(parent=self.painel_custom, model='quad', scale=(0.5, 0.5), color=color.rgba(30, 30, 40, 240))
        Text(parent=self.painel_custom, text="CUSTOMIZAR PERSONAGEM", position=(-0.2, 0.20), scale=1.1, color=color.cyan)
        
        Button(parent=self.painel_custom, text="Roupa Azul", position=(0, 0.08), scale=(0.35, 0.05), color=color.blue, on_click=Func(self.mudar_cor_roupa, color.blue))
        Button(parent=self.painel_custom, text="Roupa Vermelha", position=(0, 0.01), scale=(0.35, 0.05), color=color.red, on_click=Func(self.mudar_cor_roupa, color.red))
        Button(parent=self.painel_custom, text="Roupa Verde", position=(0, -0.06), scale=(0.35, 0.05), color=color.green, on_click=Func(self.mudar_cor_roupa, color.green))
        Button(parent=self.painel_custom, text="Fechar [C]", position=(0, -0.16), scale=(0.35, 0.05), color=color.dark_gray, on_click=self.alternar_customizacao)

    def mudar_cor_roupa(self, nova_cor):
        rpg.cor_roupa = nova_cor
        notificar("Cor da roupa alterada!", color.lime)

    def atualizar_hud(self):
        self.txt_status.text = (
            f"Classe: {rpg.classe} (Nv.{rpg.nivel}) | XP: {rpg.xp}/{rpg.xp_proximo}\n"
            f"HP: {rpg.hp}/{rpg.hp_max} | Mana: {int(rpg.mp)}/{rpg.mp_max} | Arma: {rpg.arma_equipada}"
        )
        if mundo.modo == "REINO":
            self.txt_local.text = "Local: Reino Principal"
        else:
            self.txt_local.text = f"Masmorra: Andar -{mundo.andar_masmorra}"

    def alternar_inventario(self):
        self.painel_inv.enabled = not self.painel_inv.enabled
        mouse.locked = not self.painel_inv.enabled
        player.enabled = not self.painel_inv.enabled
        if self.painel_inv.enabled:
            self.atualizar_inventario()

    def alternar_customizacao(self):
        self.painel_custom.enabled = not self.painel_custom.enabled
        mouse.locked = not self.painel_custom.enabled
        player.enabled = not self.painel_custom.enabled

    def atualizar_inventario(self):
        for b in self.botoes_inv:
            destroy(b)
        self.botoes_inv.clear()

        for idx, item in enumerate(rpg.inventario[:8]):
            y_pos = 0.15 - (idx * 0.06)
            btn = Button(
                parent=self.painel_inv,
                text=f"{idx+1}. {item}",
                position=(0, y_pos),
                scale=(0.5, 0.05),
                color=color.dark_gray,
                on_click=Func(rpg.usar_item, idx)
            )
            self.botoes_inv.append(btn)

def notificar(msg, cor=color.white):
    hud.txt_aviso.text = msg
    hud.txt_aviso.color = cor

# ==============================================================================
# INICIALIZAÇÃO E LOOP PRINCIPAL
# ==============================================================================
AmbientLight(color=color.rgb(180, 180, 190))
DirectionalLight(y=30, z=20, shadows=True)

player = FirstPersonController(speed=8)
rpg = SistemaJogador(player)
mundo = GerenciadorMundo()
hud = InterfaceRPG()

mundo.carregar_reino(player)

def lancar_magia():
    custo = CLASSES_INFO[rpg.classe]["custo_mana"]
    if rpg.mp < custo:
        notificar("Mana insuficiente!", color.red)
        return
    rpg.mp -= custo
    dano_magico = int(rpg.dano_atual() * 1.8)

    if rpg.classe == "Guerreiro":
        notificar("GOLPE SÍSMICO!", color.orange)
        for ent in list(mundo.entidades_ativas):
            if hasattr(ent, 'eh_monstro') and distance(player.position, ent.position) < 6.0:
                mundo.aplicar_dano_monstro(ent, dano_magico)
    elif rpg.classe == "Arqueiro":
        notificar("DISPARO TRIPLO!", color.lime)
        for angulo in (-10, 0, 10):
            dir_f = Quaternion.from_axis_angle(Vec3(0, 1, 0), math.radians(angulo)).xform(camera.forward)
            Projetil(camera.world_position + camera.forward, dir_f, 30, int(dano_magico * 0.7), color.lime, 0.2)
    elif rpg.classe == "Mago":
        notificar("BOLA DE FOGO!", color.red)
        Projetil(camera.world_position + camera.forward, camera.forward, 22, dano_magico, color.orange, 0.4, explosivo=True)

def input(key):
    if key == 'i':
        hud.alternar_inventario()
        return
    if key == 'c':
        hud.alternar_customizacao()
        return

    if hud.painel_inv.enabled or hud.painel_custom.enabled:
        return

    if key == '1':
        rpg.trocar_classe("Guerreiro")
    elif key == '2':
        rpg.trocar_classe("Arqueiro")
    elif key == '3':
        rpg.trocar_classe("Mago")
    elif key == 'q':
        lancar_magia()

    elif key == 'left mouse down':
        rpg.modelo_mao.animate_position((0.45, -0.4, 0.5), duration=0.06)
        invoke(rpg.modelo_mao.animate_position, (0.45, -0.4, 0.7), duration=0.1, delay=0.06)

        if rpg.classe == "Guerreiro":
            if mouse.hovered_entity and hasattr(mouse.hovered_entity, 'eh_monstro'):
                if distance(player.position, mouse.hovered_entity.position) < 4.0:
                    mundo.aplicar_dano_monstro(mouse.hovered_entity, rpg.dano_atual())
        elif rpg.classe == "Arqueiro":
            Projetil(camera.world_position + camera.forward, camera.forward, 35, rpg.dano_atual(), color.yellow, 0.15)
        elif rpg.classe == "Mago":
            Projetil(camera.world_position + camera.forward, camera.forward, 25, rpg.dano_atual(), color.cyan, 0.25)

def update():
    if rpg.mp < rpg.mp_max:
        rpg.mp = min(rpg.mp_max, rpg.mp + 3 * time.dt)

    for p in list(projeteis_ativos):
        p.atualizar()

    if mundo.portal_masmorra and distance(player.position, mundo.portal_masmorra.position) < 2.5:
        if mundo.modo == "REINO":
            mundo.carregar_andar_masmorra(player, 1)
        else:
            mundo.carregar_andar_masmorra(player, mundo.andar_masmorra + 1)

    if mundo.portal_retorno and distance(player.position, mundo.portal_retorno.position) < 2.5:
        mundo.carregar_reino(player)

    for ent in list(mundo.entidades_ativas):
        if hasattr(ent, 'eh_monstro'):
            dist = distance(ent.position, player.position)
            if dist < 15 and dist > 1.8:
                ent.look_at_2d(player.position, axis='y')
                ent.position += ent.forward * ent.velocidade * time.dt
            elif dist <= 1.8:
                ent.cooldown_ataque -= time.dt
                if ent.cooldown_ataque <= 0:
                    rpg.hp -= ent.dano
                    ent.cooldown_ataque = 1.2
                    notificar(f"Recebeu {ent.dano} de dano!", color.red)
                    if rpg.hp <= 0:
                        notificar("Você foi derrotado! Retornando...", color.red)
                        rpg.recalcular_status(curar_tudo=True)
                        mundo.carregar_reino(player)

    hud.atualizar_hud()

app.run()