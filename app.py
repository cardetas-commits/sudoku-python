"""
Jogo de Sudoku — Interface estilo Sudoku.com (Streamlit).
"""

import time
import streamlit as st
from sudoku import (
    generate_full_board,
    create_puzzle,
    solve,
    check_board,
    is_complete,
    find_empty,
    get_hint_cell,
)
from copy import deepcopy

# Níveis de dificuldade como na imagem (mapeamento para chaves em sudoku.py)
DIFFICULTIES = ["Fácil", "Média", "Difícil", "Especialista", "Mestra", "Génio"]
DIFF_KEY = {
    "Fácil": "fácil",
    "Média": "média",
    "Difícil": "difícil",
    "Especialista": "especialista",
    "Mestra": "mestra",
    "Génio": "génio",
}


def init_session_state():
    if "puzzle" not in st.session_state:
        st.session_state.puzzle = None
    if "solution" not in st.session_state:
        st.session_state.solution = None
    if "current" not in st.session_state:
        st.session_state.current = None
    if "fixed" not in st.session_state:
        st.session_state.fixed = set()
    if "errors" not in st.session_state:
        st.session_state.errors = []
    if "selected_cell" not in st.session_state:
        st.session_state.selected_cell = None
    if "undo_stack" not in st.session_state:
        st.session_state.undo_stack = []
    if "error_count" not in st.session_state:
        st.session_state.error_count = 0
    if "difficulty" not in st.session_state:
        st.session_state.difficulty = "Média"
    if "game_start_time" not in st.session_state:
        st.session_state.game_start_time = None
    if "paused" not in st.session_state:
        st.session_state.paused = False
    if "paused_elapsed" not in st.session_state:
        st.session_state.paused_elapsed = 0.0
    if "hint_count" not in st.session_state:
        st.session_state.hint_count = 3


def new_game(difficulty: str):
    diff_key = DIFF_KEY.get(difficulty, "média")
    full = generate_full_board()
    puzzle = create_puzzle(full, diff_key)
    solution = deepcopy(puzzle)
    solve(solution)
    fixed = {(r, c) for r in range(9) for c in range(9) if puzzle[r][c] != 0}
    st.session_state.puzzle = puzzle
    st.session_state.solution = solution
    st.session_state.current = deepcopy(puzzle)
    st.session_state.fixed = fixed
    st.session_state.errors = []
    st.session_state.selected_cell = None
    st.session_state.undo_stack = []
    st.session_state.error_count = 0
    st.session_state.difficulty = difficulty
    st.session_state.game_start_time = time.time()
    st.session_state.paused = False
    st.session_state.paused_elapsed = 0.0
    st.session_state.hint_count = 3


def format_elapsed(seconds: float) -> str:
    m = int(seconds) // 60
    s = int(seconds) % 60
    return f"{m:02d}:{s:02d}"


def get_elapsed_seconds() -> float:
    if st.session_state.game_start_time is None:
        return 0.0
    if st.session_state.paused:
        return st.session_state.paused_elapsed
    # Após retomar, game_start_time foi ajustado para (now - paused_elapsed), logo este valor já é o total
    return time.time() - st.session_state.game_start_time


def apply_pause():
    if st.session_state.paused:
        # Retomar: o tempo continua a partir de paused_elapsed
        st.session_state.game_start_time = time.time() - st.session_state.paused_elapsed
        st.session_state.paused = False
    else:
        # Pausar: guardar tempo decorrido até agora
        st.session_state.paused_elapsed = time.time() - st.session_state.game_start_time
        st.session_state.paused = True


def main():
    st.set_page_config(
        page_title="Sudoku",
        page_icon="🔢",
        layout="wide",
        initial_sidebar_state="collapsed",
    )

    init_session_state()

    # CSS estilo Sudoku.com: grelha delineada 3x3, hover na linha/coluna, painel compacto
    st.markdown("""
    <style>
    /* Cabeçalho */
    .sudoku-header { font-size: 1.5rem; font-weight: 700; color: #1a1a2e; margin-bottom: 0.5rem; }
    /* Barra de dificuldade */
    .diff-bar { display: flex; gap: 0.5rem; flex-wrap: wrap; margin-bottom: 1rem; align-items: center; }
    .diff-bar .stButton > button { border-radius: 20px; padding: 0.4rem 1rem; font-weight: 500; }
    .diff-bar .stButton > button[kind="primary"] { background: #4A90D9; color: white; }
    /* Grelha 9x9: bordas finas + bordas grossas entre blocos 3x3 (estilo Sudoku.com) */
    #sudoku-grid-wrapper .stButton > button {
        width: 2.8rem; height: 2.8rem; min-width: 2.8rem; padding: 0;
        font-size: 1.2rem; font-weight: 600; border-radius: 2px;
        border: 1px solid #c4c4c4; background: #fff; color: #1a1a2e;
    }
    /* Bordas grossas entre blocos 3x3 (aplicadas via JS: .cell-border-r, .cell-border-b) */
    .cell-border-r { border-right: 2px solid #1a1a2e !important; }
    .cell-border-b { border-bottom: 2px solid #1a1a2e !important; }
    /* Hover: linha e coluna em cinzento claro */
    button.hover-cross { background: #e8e8e8 !important; }
    button.sudoku-cell:hover { background: #e8e8e8 !important; }
    /* Célula selecionada mantém azul claro */
    button.sudoku-cell[kind="primary"], .stButton > button[kind="primary"] { background: #cce5ff !important; border-color: #4A90D9 !important; color: #1a1a2e !important; }
    .stButton > button[kind="primary"]:hover { background: #b3d7ff !important; }
    .cell-error .stButton > button { background: #ffcccc !important; border-color: #e74c3c !important; }
    /* Painel direito: Tempo, Erros, Pausar em linha e mais pequenos */
    .metrics-row { display: flex; align-items: center; gap: 1rem; margin-bottom: 0.75rem; font-size: 0.85rem; }
    .metrics-row .metric-box { padding: 0.25rem 0.5rem; }
    /* Teclado numérico ao lado da grelha */
    .numpad .stButton > button { width: 2.8rem; height: 2.8rem; font-size: 1.2rem; font-weight: 600; border-radius: 8px; }
    </style>
    """, unsafe_allow_html=True)

    # Cabeçalho
    st.markdown('<p class="sudoku-header">Sudoku</p>', unsafe_allow_html=True)

    # Barra de dificuldade (horizontal)
    st.markdown('<div class="diff-bar">', unsafe_allow_html=True)
    st.caption("Dificuldade:")
    diff_cols = st.columns([1, 1, 1, 1, 1, 1, 2])
    for i, d in enumerate(DIFFICULTIES):
        with diff_cols[i]:
            if st.button(
                d,
                key=f"diff_{d}",
                type="primary" if st.session_state.difficulty == d else "secondary",
                use_container_width=True,
            ):
                st.session_state.difficulty = d
                new_game(d)
                st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

    # Se ainda não há jogo, criar um
    if st.session_state.puzzle is None:
        new_game(st.session_state.difficulty)
        st.rerun()

    current = st.session_state.current
    fixed = st.session_state.fixed
    solution = st.session_state.solution
    selected = st.session_state.selected_cell
    errors_set = set(st.session_state.errors)

    # Layout principal: grelha à esquerda | teclado numérico e controlos à direita (ao lado dos quadrados)
    col_grid, col_ctrl = st.columns([3, 1])

    with col_grid:
        # Marcador para o JS encontrar a grelha; delineação 3x3 e hover feitos em JS
        st.markdown('<div class="sudoku-grid-anchor" id="sudoku-grid-anchor"></div>', unsafe_allow_html=True)
        for r in range(9):
            st.markdown(f'<div class="sudoku-grid-row" data-row="{r}"></div>', unsafe_allow_html=True)
            row_cols = st.columns(9)
            for c in range(9):
                with row_cols[c]:
                    val = current[r][c]
                    label = str(val) if val else " "
                    is_selected = selected == (r, c)
                    is_fixed = (r, c) in fixed
                    is_error = (r, c) in errors_set
                    key = f"cell_{r}_{c}"
                    if st.button(
                        label,
                        key=key,
                        type="primary" if is_selected else "secondary",
                        use_container_width=True,
                    ):
                        st.session_state.selected_cell = (r, c)
                        st.rerun()

    with col_ctrl:
        # 1. Tempo, Erros e Pausar — mais pequenos e em linha (estilo Sudoku.com)
        m1, m2, m3 = st.columns(3)
        elapsed = get_elapsed_seconds()
        with m1:
            st.caption("Tempo")
            st.markdown(f"**{format_elapsed(elapsed)}**")
        with m2:
            st.caption("Erros")
            st.markdown(f"**{st.session_state.error_count}/3**")
        with m3:
            st.caption("")
            if st.button("⏸ Pausar" if not st.session_state.paused else "▶ Retomar", key="pause"):
                apply_pause()
                st.rerun()

        # 2. Teclado numérico ao lado dos quadrados (logo abaixo de Tempo/Erros/Pausar)
        st.caption("Teclado numérico")
        for row in range(3):
            num_cols = st.columns(3)
            for col in range(3):
                n = row * 3 + col + 1
                with num_cols[col]:
                    if st.button(str(n), key=f"num_{n}", use_container_width=True):
                        if selected and selected not in fixed:
                            r, c = selected
                            old = current[r][c]
                            st.session_state.current[r][c] = n
                            st.session_state.undo_stack.append((r, c, old))
                            if solution[r][c] != n:
                                st.session_state.error_count = min(
                                    3, st.session_state.error_count + 1
                                )
                                if (r, c) not in st.session_state.errors:
                                    st.session_state.errors.append((r, c))
                            elif (r, c) in st.session_state.errors:
                                st.session_state.errors.remove((r, c))
                                st.session_state.error_count = max(
                                    0, st.session_state.error_count - 1
                                )
                            st.rerun()

        st.divider()

        # 3. Botões de ação: Desfazer, Apagar, Dicas
        ac1, ac2, ac3 = st.columns(3)
        with ac1:
            if st.button("↩ Desfazer", key="undo", use_container_width=True):
                if st.session_state.undo_stack:
                    r, c, prev = st.session_state.undo_stack.pop()
                    st.session_state.current[r][c] = prev
                    if (r, c) in st.session_state.errors:
                        st.session_state.errors.remove((r, c))
                        st.session_state.error_count = max(0, st.session_state.error_count - 1)
                    st.rerun()
        with ac2:
            if st.button("🧹 Apagar", key="erase", use_container_width=True):
                if selected and selected not in fixed:
                    r, c = selected
                    old = current[r][c]
                    st.session_state.undo_stack.append((r, c, old))
                    st.session_state.current[r][c] = 0
                    if (r, c) in st.session_state.errors:
                        st.session_state.errors.remove((r, c))
                        st.session_state.error_count = max(0, st.session_state.error_count - 1)
                    st.rerun()
        with ac3:
            hint_label = f"💡 Dica ({st.session_state.hint_count})"
            if st.button(hint_label, key="hint", use_container_width=True):
                if st.session_state.hint_count > 0:
                    hint = get_hint_cell(st.session_state.current, solution)
                    if hint:
                        r, c, val = hint
                        old = st.session_state.current[r][c]
                        st.session_state.current[r][c] = val
                        st.session_state.undo_stack.append((r, c, old))
                        st.session_state.hint_count -= 1
                        st.rerun()

        st.divider()
        if st.button("Novo jogo", type="primary", key="new_game", use_container_width=True):
            new_game(st.session_state.difficulty)
            st.rerun()

    # JavaScript: delineação 3x3 (bordas grossas) + hover linha/coluna em cinzento claro
    st.markdown("""
    <script>
    (function() {
        function run() {
            var anchor = document.getElementById('sudoku-grid-anchor');
            if (!anchor || !anchor.parentElement) { setTimeout(run, 100); return; }
            anchor.parentElement.id = 'sudoku-grid-wrapper';
            var wrapper = document.getElementById('sudoku-grid-wrapper');
            var buttons = wrapper.querySelectorAll('.stButton > button');
            if (buttons.length !== 81) { setTimeout(run, 100); return; }
            for (var i = 0; i < 81; i++) {
                var r = Math.floor(i / 9), c = i % 9;
                buttons[i].setAttribute('data-row', r);
                buttons[i].setAttribute('data-col', c);
                buttons[i].classList.add('sudoku-cell');
                if (c === 2 || c === 5 || c === 8) buttons[i].classList.add('cell-border-r');
                if (r === 2 || r === 5 || r === 8) buttons[i].classList.add('cell-border-b');
            }
            function clearHover() {
                for (var j = 0; j < 81; j++) buttons[j].classList.remove('hover-cross');
            }
            for (var i = 0; i < 81; i++) {
                (function(idx) {
                    var btn = buttons[idx];
                    var r = btn.getAttribute('data-row'), c = btn.getAttribute('data-col');
                    btn.addEventListener('mouseenter', function() {
                        clearHover();
                        for (var j = 0; j < 81; j++) {
                            var b = buttons[j];
                            if (b.getAttribute('data-row') === r || b.getAttribute('data-col') === c)
                                b.classList.add('hover-cross');
                        }
                    });
                    btn.addEventListener('mouseleave', clearHover);
                })(i);
            }
        }
        if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', run);
        else run();
    })();
    </script>
    """, unsafe_allow_html=True)

    # Mensagens: 3 erros ou vitória
    if st.session_state.error_count >= 3:
        st.error("Atingiu 3 erros. Clique em **Novo jogo** para recomeçar.")
    elif is_complete(current):
        ok, _ = check_board(current, solution)
        if ok:
            st.balloons()
            st.success("Parabéns! Completou o Sudoku corretamente.")
        else:
            st.warning("Tabuleiro completo, mas com erros. Use **Desfazer** ou **Novo jogo**.")


if __name__ == "__main__":
    main()
