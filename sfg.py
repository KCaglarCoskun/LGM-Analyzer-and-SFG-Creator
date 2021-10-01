import networkx as nx
import matplotlib.pyplot as plt
import pickle

SFG = nx.DiGraph()

# !!! Adding nodes seperately might be redundant !
# Nodes
vNodeList = ['V1','V2','V3','V4','V5','V6','V7']
iNodeList = ['I1','I2','I3','I4','I5','I6','I7']
allNodeList = vNodeList + iNodeList
SFG.add_nodes_from(allNodeList)

# Edges
# KVL
b5edgeList = [('V2','V5',{'gain': '-1'}),('V1','V5',{'gain': '1'})]
b6edgeList = [('V3','V6',{'gain': '-1'}),('V2','V6',{'gain': '1'})]
b7edgeList = [('V4','V7',{'gain': '-1'}),('V3','V7',{'gain': '1'})]
# KCL
b1edgeList = [('I5','I1',{'gain': '-1'})]
b2edgeList = [('I5','I2',{'gain': '1'}),('I6','I2',{'gain': '-1'})]
b3edgeList = [('I6','I3',{'gain': '1'}),('I7','I3',{'gain': '-1'})]
b4edgeList = [('I7','I4',{'gain': '1'})]
# Elementary Equations
rEdgeList = [('V5','I5',{'gain': '1/R_1'})]
cEdgeList = [('I2','V2',{'gain': '1/C_1*s'}),('I3','V3',{'gain': '1/C_2*s'}),('I4','V4',{'gain': '1/C_3*s'})]
lEdgeList = [('V6','I6',{'gain': '1/L_1*s'}),('V7','I7',{'gain': '1/L_2*s'})]
# Merge
kvlEdgeList = b5edgeList + b6edgeList + b7edgeList
kclEdgeList = b1edgeList + b2edgeList + b3edgeList + b4edgeList
elemEdgeList = rEdgeList + cEdgeList + lEdgeList
allEdgeList = kvlEdgeList + kclEdgeList + elemEdgeList
SFG.add_edges_from(allEdgeList)

# Saving
filename = 'linEx1_sfgManual.pickle'
outfile = open(filename,'wb') # Open/Create file
pickle.dump(SFG,outfile) # Write object to file
outfile.close()

# Drawing

# I thought that this might also work, be the results are way worse.
# pos_mid=nx.kamada_kawai_layout(SFG)
# pos_mid=nx.planar_layout(SFG)
# pos_mid=nx.circular_layout(SFG)
# pos=nx.spring_layout(SFG,1,pos_mid,None,3000)

# I used this method before and the results were good. But it requires to graph builders and is more complicated than using graphviz with neato.
# Might want to add a try-catch structure since graph might not be planar. Bipartite is a good alternative
# pos_mid=nx.planar_layout(SFG)
# pos=nx.kamada_kawai_layout(SFG,None,pos_mid,None,20)
    
pos=nx.nx_pydot.graphviz_layout(SFG)

# I wanted to scale positions but it did not work for some reason.
# for key in pos:
    # pos[key] *= 20

cm = 1/2.54
fig, ax = plt.subplots(figsize=(30*cm,15*cm))
nx.draw_networkx(SFG,pos,arrowsize=10,node_size=400,font_size=7)
labels = nx.get_edge_attributes(SFG,'gain')
nx.draw_networkx_edge_labels(SFG,pos,edge_labels=labels,font_size=7,rotate=False)
plt.axis('off')
plt.savefig('linEx1_sfgManual.pdf',bbox_inches="tight",pad_inches=0)

# DEBUGGING
# print(list(G.edges)) # Get list of edges
# print(G.edges['V5','I5']['gain']) # Get edge attribute

# print(cg.loops()) # To get all loops
# cg.draw()
# plt.savefig('commonSourceSS_circuitGraph.png')