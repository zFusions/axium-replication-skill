# Install it, step by step

For people who have never added a plugin to Claude. You do this once, then the updates can come by themselves.

The names of the buttons below are in English. If your Claude is in another language, look for the same words translated. They can also move a little from one version of the app to the next.

## Before you start

- The [Claude desktop app](https://claude.ai/download), signed in.
- [Blender](https://www.blender.org/download/), free. The skill builds the models with it.
- [Python](https://www.python.org/downloads/) 3.10 or newer. On Windows, tick **Add Python to PATH** in the installer. Then open a terminal and run `pip install numpy scipy pillow`.

## 1. Add the marketplace

A marketplace is only an address where Claude finds plugins. Here, it is this GitHub page.

1. In the left column of the app, open **Customize**, then **Plugins**. In some versions, **Plugins** is directly in the left column.
2. Click **Add**, then **Add marketplace**.
3. Claude asks for a GitHub repository. Paste this and confirm:

```
zFusions/axium-replication-skill
```

## 2. Install the plugin

1. Open the `axium` marketplace that has just appeared.
2. Choose the plugin `axium` and click **Add**.

## 3. Turn on the updates

1. Stay on the **Plugins** page and open the options of the `axium` marketplace.
2. Turn on **Sync automatically**.

When a new version comes out here, Claude then gets it without you doing anything. It can take a while. To get it at once, choose **Check for updates**.

## 4. Use it

1. Open the **Code** tab of the app. The skill needs Blender on your computer, and a normal chat cannot run it.
2. Choose an empty folder for your model.
3. Drop your picture in the message and type:

```
/axium:replication remake this model 1:1
```

A model takes from 40 minutes to a few hours, depending on the object and your computer.

## In the terminal instead

Type these in Claude Code, one at a time:

```
/plugin marketplace add zFusions/axium-replication-skill
```

```
/plugin install axium@axium
```

For the updates, type `/plugin`, open **Marketplaces**, choose `axium` and turn on auto-update. It is off until you do it. After an update, type `/reload-plugins` or restart Claude Code.

## It does not work?

| What you see | What to do |
|---|---|
| `/axium:replication` does not appear | Start a new session in the **Code** tab, or restart the app |
| Claude does not find Blender | Tell it where Blender is installed on your computer |
| `No module named numpy` | Run `pip install numpy scipy pillow` again |
| You still have an old version | **Check for updates**, then start a new session |
