"""Package-specific interface text. Keep user data and naming decisions independent of the UI."""

from xps_bone_names import LANGUAGE


def tr(chinese: str, english: str) -> str:
    """Choose a label or format string before inserting any user data."""
    return english if LANGUAGE == "en" else chinese


# The planner uses the original diagnostic keys when deciding which chains need review.
# Translate only at the display boundary, after all decisions have been made.
_NOTES = {
    "未分类": "Unclassified",
    "末端或物理辅助骨": "End bone or physics helper",
    "耳饰": "Earring",
    "耳部名称或材质": "Ear name or material",
    "尾部材质或名称": "Tail material or name",
    "飘带材质或名称": "Ribbon material or name",
    "挂饰名称或材质": "Ornament name or material",
    "头饰材质长链，复核": "Check this long chain on a head accessory",
    "头部装饰": "Head accessory",
    "头发名称或材质": "Hair name or material",
    "头部带状链，复核": "Check this ribbon near the head",
    "头部缩写链，复核": "Check abbreviated names near the head",
    "头部附件，类别待定": "Unclassified head accessory",
    "手臂带状链，复核": "Check this ribbon near the arm",
    "裙摆材质": "Skirt material",
    "腰部后摆，复核": "Check the back panel at the waist",
    "重复裙名，缺少腰部依据": "Reused skirt name without a clear waist attachment",
    "裙摆名称": "Skirt name",
    "腰部重复裙名，复核": "Check the reused skirt name at the waist",
    "手动指定": "Assigned manually",
    "整链无直接权重，保留原名": "No weights on this chain. Original names kept",
    "无直接权重，保留原名": "No direct weights. Original name kept",
    "IK、D 骨、扭转或辅助骨，复核传动": "Check the rig controls for this IK, D, twist or helper bone",
    "名称证据冲突": "Conflicting bone aliases",
    "人体别名": "Body bone alias",
    "存在 D 链，复核实际权重": "D chain found. Check the weights",
    "近中轴，改用权重中心": "Near the midline. Using the weight centroid",
    "权重与骨位方向不一致": "Weights and bone position suggest different directions",
    "距中轴太近，方位未知": "Too close to the midline to determine direction",
    "角度接近分界": "Near a direction boundary",
    "单节或链不完整": "Single bone or incomplete chain",
    "非下垂链": "Chain does not hang down",
    "根部高度异常": "Unusual root height",
    "无可靠镜像": "No reliable mirror match",
    "两侧节数不同": "Different bone counts on each side",
    "无直接权重": "No direct weights",
    "缺少坐标系，复核方向": "Missing reference axes. Check direction",
    "腰后中轴长链向后延伸，复核": "Check the long chain extending behind the waist",
    "同向多链，检查层次": "Multiple chains in one direction. Check the layers",
}


def explain(note: str) -> str:
    """Display a planner note or a list of notes without translating arbitrary names."""
    if LANGUAGE != "en":
        return note
    for prefix, label in (("目标冲突 ", "Target name conflict  "), ("人体候选重复 ", "Duplicate body match  ")):
        if note.startswith(prefix):
            return label + note[len(prefix) :]
    return " / ".join(_NOTES.get(part, part) for part in note.split(" / "))
