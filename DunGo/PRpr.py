import networkx as nx
import matplotlib.pyplot as plt

def draw_dungeon_graph(root_node, visited=None):
    G = nx.DiGraph()
    labels = {}
    node_colors = []
    pos = {}
    counter = [0]

    # Short labels keep large dungeon maps readable
    short_names = {
        "Hall": "H",
        "Corner": "C",
        "T-bone": "T",
        "Four-way": "4W",
        "Dead End": "DE",
        "Room (1 exit)": "R1",
        "Room (2 exits)": "R2",
        "Room (3 exits)": "R3",
        "Room (dead end)": "R(DE)",
        "Stair Case": "SC",
    }

    # Count leaf slots so branches never overlap horizontally
    def get_width(node):
        if not node["children"]:
            return 1
        return sum(get_width(child) for child in node["children"])

    def add_nodes(node, parent_id=None, depth=0, x_start=0):
        node_id = counter[0]
        counter[0] += 1

        width = get_width(node)
        x_center = x_start + width / 2.0
        pos[node_id] = (x_center, -depth)

        G.add_node(node_id)
        labels[node_id] = short_names.get(node["type"], node["type"])

        # Color logic: green = explored, gold = Stair Case exit, light blue = unexplored
        if node["type"] == "Stair Case" and visited and id(node) in visited:
            node_colors.append("limegreen")
        elif node["type"] == "Stair Case":
            node_colors.append("gold")
        elif visited and id(node) in visited:
            node_colors.append("lightgreen")
        else:
            node_colors.append("lightblue")

        if parent_id is not None:
            G.add_edge(parent_id, node_id)

        current_x = x_start
        for child in node["children"]:
            child_w = get_width(child)
            add_nodes(child, node_id, depth + 1, current_x)
            current_x += child_w

    total_width = get_width(root_node)
    add_nodes(root_node, x_start=0)

    # Scale figure size automatically for bigger dungeons
    fig_w = max(10, min(24, total_width * 0.7))
    fig_h = max(7, min(14, max(abs(y) for _, y in pos.values()) * 1.1 + 2))
    node_size = max(250, min(1400, int(9000 / max(1, len(G.nodes)))))
    font_size = max(6, min(9, int(80 / max(1, total_width))))

    plt.figure(figsize=(fig_w, fig_h))
    nx.draw(
        G,
        pos,
        labels=labels,
        with_labels=True,
        node_color=node_colors,
        node_size=node_size,
        font_size=font_size,
        font_weight="bold",
        edge_color="gray",
        arrows=True,
        arrowsize=8,
    )

    legend_text = (
        "H=Hall | C=Corner | T=T-bone | 4W=Four-way | DE=Dead End | "
        "R1/R2/R3=Room | R(DE)=Room Dead End | SC=Stair Case"
    )
    plt.title("Procedural Dungeon Map (Green = Explored, Gold = Stair Case)")
    plt.figtext(0.5, 0.01, legend_text, ha="center", fontsize=8)
    plt.subplots_adjust(left=0.02, right=0.98, top=0.93, bottom=0.06)
    plt.show()

def print_tree(node, indent="", is_last=True):
    connector = "└── " if is_last else "├── "
    print(f"{indent}{connector}{node['type']}")

    # Adjust spacing for the children below this branch
    new_indent = indent + ("    " if is_last else "│   ")
    children = node["children"]

    for i, child in enumerate(children):
        print_tree(child, new_indent, i == len(children) - 1)
