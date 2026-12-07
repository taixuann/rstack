import { Config } from "@remotion/cli/config";

Config.setVideoImageFormat("png");
// The capture is a plain .txt file, imported as a string.
Config.overrideWebpackConfig((config) => ({
  ...config,
  module: { ...config.module, rules: [...(config.module?.rules ?? []), { test: /\.txt$/, type: "asset/source" }] },
}));
