# Roadmap: Haval H6 PHEV35

Itens futuros. O que falta para o port atual fica em [pendencias/ideias.md](pendencias/ideias.md).

## 1. Parar em sinal vermelho e placa de pare

- **Objetivo:** parar com confiança em semáforo vermelho e placa de pare.
- **O que já existe:** nesta base (openpilot 1.0), parar no vermelho e sair no verde já vem ligado com o ACC do openpilot (ajuste **autospeed**). Não há mais Experimental Mode para ligar.
- **Pré-requisitos:** longitudinal do openpilot estável e validado no PHEV35 (parada, arrancada, rampa).
- **Abordagem:** nenhum código novo. Validar em rotas gravadas e depois em trajetos curtos.

## 2. Reduzir em lombadas

- **Objetivo:** chegar às lombadas já devagar.
- **Pré-requisitos:** os mesmos do item 1, e o planner aceitar um limite de velocidade externo.
- **Abordagens:**
  - (a) Mapa: dados do OSM (`traffic_calming=bump/hump`) mais GPS, convertidos em limite de velocidade antes do ponto.
  - (b) Visão: um detector leve próprio (lombada, placa ou pintura) rodando em paralelo no comma. Avaliar o custo de GPU.
  - (c) Ver o que o sunnypilot e o frogpilot já têm antes de escrever do zero.

## 3. Melhorar a visão com modelos auxiliares

- **Objetivo:** reconhecer o que o modelo da comma não trata bem no Brasil: lombada, buraco, placas brasileiras.
- **Pré-requisitos:** rlogs e vídeos do próprio carro, rotulados; os itens 1 e 2 funcionando.
- **Abordagem:** retreinar o modelo de direção da comma não é prático. O caminho realista é somar modelos auxiliares próprios, treinados e validados com os dados do carro.
- **Regras de segurança:**
  - roda em processo separado;
  - a saída só pode **reduzir** a velocidade-alvo; nunca acelera e nunca esterça;
  - limites de desaceleração e de jerk;
  - falha, timeout ou baixa confiança = sem efeito;
  - o panda continua limitando tudo;
  - aviso na tela quando estiver agindo e opção para desligar.
- **Infra:**
  - inferência sempre no comma, a poucos Hz, sem atrasar o modelo principal;
  - treino local; nuvem paga só para treinos maiores ou rotulagem.

## 4. Sensores de estacionamento e ponto cego

- **Objetivo:** mapear no CAN os sensores de estacionamento e o ponto cego (`RADAR_BEHIND`) do PHEV35.
- **O que se sabe:** segundo o Sato e fontes públicas, o H6 tem 1 câmera frontal, 4 câmeras 360, 2 radares de canto traseiros e 12 ultrassônicos, sem radar frontal nem lidar. O port já usa `radarUnavailable=True`. Falta confirmar no CAN do PHEV35.
- **Pré-requisitos:** o hardware CAN do Gustavo.
- **Abordagem:** gravar rotas com cada sensor acionado isolado e mapear os sinais no cabana.

## 5. Levar o port para outros projetos (opcional)

- **Objetivo:** propor o MK4 na comma ou levar o port para o sunnypilot.
- **Pré-requisitos:** decisão do Gustavo; checklist da comma completo; rota pública do PHEV35.
- **Abordagem:** um PR sem os modos de engate, separado do fork.

## 6. Distância do carro da frente pela câmera original

- **Objetivo:** usar o alvo que a câmera do carro já calcula (0x2B8: distância e velocidade relativa) junto com o modelo.
- **O que se sabe:** os sinais batem com os logs do PHEV19 ([comparação](pendencias/zhpilot.md)).
- **Pré-requisitos:** descobrir o CRC do 0x2B8. Sem ele, o sinal não entra no controle.
