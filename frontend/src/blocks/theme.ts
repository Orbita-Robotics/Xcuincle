import * as Blockly from "blockly/core";

/** Look of the block editor: soft grey workspace, rounded blocks, same fonts as the rest of the app. */
export const theme = Blockly.Theme.defineTheme("robobloques", {
  name: "robobloques",
  base: Blockly.Themes.Classic,
  fontStyle: { family: "Inter, system-ui, sans-serif", weight: "600", size: 11 },
  componentStyles: {
    workspaceBackgroundColour: "#ffffff",
    toolboxBackgroundColour: "#f4f4f8",
    toolboxForegroundColour: "#0d0d12",
    flyoutBackgroundColour: "#f4f4f8",
    flyoutForegroundColour: "#0d0d12",
    flyoutOpacity: 1,
    scrollbarColour: "#c9c9d6",
    scrollbarOpacity: 0.8,
    insertionMarkerColour: "#3a1fd6",
    insertionMarkerOpacity: 0.3,
    cursorColour: "#3a1fd6",
  },
});
