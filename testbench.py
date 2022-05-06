from lcapy import Circuit
import lgm
import sfg
import lgm_drawing
import sfg_drawing
from subprocess import run

cct = Circuit("""
V 1 0 {v(t)}; down
R1 1 2; right
L 2 3; right=1.5, i={i_L}
R2 3 0_3; down=1.5, i={i_{R2}}, v={v_{R2}}
W 0 0_3; right
W 3 3_a; right
C 3_a 0_4; down, i={i_C}, v={v_C}
W 0_3 0_4; right""")

cmg = lgm.get_multigraph(cct)
weighted_graph = lgm.weighted_edges(cct,cmg)
normal_tree = lgm.get_tree(weighted_graph)

SFG = sfg.get_sfg(cct,cmg,normal_tree)
sfg_drawing.draw_sfg(SFG)
run("pdflatex ./test.tex")

### DRAWING
# lgm_drawing.draw_circuit(cct)
# lgm_drawing.draw_normal_tree(normal_tree.copy(),cmg)