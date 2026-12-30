require("react-native-gesture-handler/jestSetup");

jest.mock("react-native-gesture-handler/ReanimatedSwipeable", () => {
  const React = require("react");
  return { __esModule: true, default: (props) => React.createElement(React.Fragment, null, props.children) };
});
