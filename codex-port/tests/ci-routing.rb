# Build the one-turn routing inputs before the credentialed CI step. Run this
# helper and the Python driver from the repository's trusted default branch.
require 'fileutils'
require 'json'
require 'pathname'
require 'yaml'

class RoutingInputs
  NAME = /\A[a-z0-9]+(?:-[a-z0-9]+)*\z/
  MARKET = 'tsh-agentic-collections-codex'
  LOADER = 'cat "$PLUGIN_ROOT/hooks/routing-context.json"'
  SKILL_FIELDS = %w[name description when_to_use paths argument-hint disable-model-invocation user-invocable].freeze

  def initialize(candidate, destination)
    @source = Pathname.new(candidate).realpath
    @out = Pathname.new(destination).expand_path
    raise "Output directory already exists" if @out.exist?
    @out.mkpath
  end

  def read(relative)
    file = @source.join(relative)
    raise "Non-regular input: #{relative}" unless file.realpath == file && file.file?
    file.read
  end

  def write(relative, data)
    file = @out.join(relative)
    file.dirname.mkpath
    file.write(data)
  end

  def json(relative)
    JSON.parse(read(relative))
  end

  def write_json(path, data)
    write(path, JSON.pretty_generate(data) + "\n")
  end

  def checked_name(name)
    raise "Invalid component name" unless name.is_a?(String) && NAME.match?(name)
    name
  end

  def declaration(path, fields, name)
    header = read(path)[/\A---\r?\n(.*?)\r?\n---\r?\n/m, 1]
    raise "Missing frontmatter: #{path}" unless header
    data = YAML.safe_load(header).select { |key, _| fields.include?(key) }
    raise "Unexpected component identity: #{path}" unless data['name'] == name && data['description'].is_a?(String)
    raise "Dynamic shell text in routing declaration: #{path}" if JSON.generate(data).gsub('`!`', '').match?(/!`|`{3}!/)
    # Selection is the entire task. Skill bodies, permissions and agent tools
    # serve execution and cannot participate in a credentialed PR evaluation.
    write(path, YAML.dump(data) + "---\n\nSelection recorded.\n")
  end

  def skills(directory)
    @source.glob("#{directory}/skills/*/SKILL.md").each do |file|
      path = file.relative_path_from(@source).to_s
      name = checked_name(file.dirname.basename.to_s)
      declaration(path, SKILL_FIELDS, name)
      policy_file = "#{directory}/skills/#{name}/agents/openai.yaml"
      next unless @source.join(policy_file).exist?
      policy = YAML.safe_load(read(policy_file)).fetch('policy', {})
      next unless policy.key?('allow_implicit_invocation')
      implicit = policy['allow_implicit_invocation']
      raise "Invalid invocation policy" unless [true, false].include?(implicit)
      write(policy_file, YAML.dump({'policy' => {'allow_implicit_invocation' => implicit}}))
    end
  end

  def packages
    upstream = json('.claude-plugin/marketplace.json')
    native = json('.agents/plugins/marketplace.json')
    originals = upstream.fetch('plugins').map { |p| checked_name(p.fetch('name')) }
    raise 'Marketplace names differ' unless native.fetch('name') == MARKET && native.fetch('plugins').map { |p| p.fetch('name') } == originals && originals.uniq == originals
    claude_entries, codex_entries = [], []
    originals.each_with_index do |name, index|
      claude = "plugins/#{name}"
      codex = "codex-port/build/plugins/#{name}"
      raise 'Unexpected upstream package location' unless upstream['plugins'][index]['source'] == "./#{claude}"
      source = {'source' => 'local', 'path' => "./#{codex}"}
      raise 'Unexpected Codex package location' unless native['plugins'][index]['source'] == source
      claude_entries << {'name' => name, 'source' => "./#{claude}"}
      codex_entries << {'name' => name, 'source' => source}
      [[claude, '.claude-plugin'], [codex, '.codex-plugin']].each do |directory, format|
        path = "#{directory}/#{format}/plugin.json"
        manifest = json(path).slice('name', 'description', 'version')
        raise "Unexpected package identity" unless manifest['name'] == name && manifest.fetch('version').match?(/\A\d+\.\d+\.\d+(?:[-+][A-Za-z0-9.-]+)*\z/)
        write_json(path, manifest)
        skills(directory)
      end
      @source.glob("#{claude}/agents/*.md").each do |agent|
        name = checked_name(agent.basename('.md').to_s)
        declaration(agent.relative_path_from(@source).to_s, %w[name description], name)
      end
      routing_hook(codex)
    end
    write_json('.claude-plugin/marketplace.json', {'name' => checked_name(upstream['name']), 'owner' => {'name' => 'The Software House'}, 'plugins' => claude_entries})
    write_json('.agents/plugins/marketplace.json', {'name' => MARKET, 'plugins' => codex_entries})
    originals
  end

  def routing_hook(directory)
    record = "#{directory}/hooks/routing-context.json"
    return unless @source.join(record).exist?
    spec = "#{directory}/hooks/hooks.json"
    groups = json(spec).fetch('hooks').fetch('SessionStart')
    group = groups.find { |g| g['hooks'] == [{'type' => 'command', 'command' => LOADER}] }
    raise "Unrecognized routing loader: #{directory}" unless group && group.keys.sort == %w[hooks matcher]
    output = json(record).fetch('hookSpecificOutput')
    raise "Invalid routing context: #{directory}" unless output.fetch('hookEventName') == 'SessionStart' && output.fetch('additionalContext').is_a?(String)
    write_json(spec, {'hooks' => {'SessionStart' => [group]}})
    write_json(record, {'hookSpecificOutput' => output.slice('hookEventName', 'additionalContext')})
  end

  def cases(names)
    files = @source.glob('evals/**/case.yaml').reject { |f| f.relative_path_from(@source).each_filename.include?('results') }
    raise 'Empty routing suite' if files.empty?
    active = 0
    files.each do |file|
      path = file.relative_path_from(@source).to_s
      bytes = read(path)
      spec = YAML.safe_load(bytes)
      next unless Array(spec.fetch('tags', [])).include?('routing')
      name = checked_name(file.dirname.basename.to_s)
      raise "Invalid case: #{name}" unless spec['name'] == name && spec['runs'] == 1
      raise "Unexpected case fields: #{name}" unless (spec.keys - %w[schema_version name description tags plugins runs execution graders]).empty?
      run = spec.fetch('execution')
      raise "Unexpected case execution: #{name}" unless run.keys.sort == %w[allowed_tools max_turns prompt] && run['allowed_tools'] == ['Skill'] && run['max_turns'] == 1 && run['prompt'].is_a?(String)
      raise "Invalid case plugins: #{name}" unless spec.fetch('plugins').all? { |s| names.any? { |n| s == @source.join('plugins', n).relative_path_from(file.dirname).to_s } }
      spec.fetch('graders').each do |g|
        keys = case g['type']
               when 'regex'
                 raise "Non-trace regex: #{name}" unless g['target'] == 'trace'
                 %w[name type target pattern match arm]
               when 'tool_used'
                 raise "Non-Skill grader: #{name}" unless g['tool'] == 'Skill'
                 %w[name type tool input_match min max arm]
               else
                 raise "Unexpected routing grader: #{name}"
               end
        raise "Unexpected grader fields: #{name}" unless (g.keys - keys).empty?
      end
      write(path, bytes)
      active += 1
    end
    raise 'No enabled routing cases' if active.zero?
  end

  def prepare
    cases(packages)
    %w[codex_fixture.py routing.py].each do |name|
      write("codex-port/tests/#{name}", File.read(File.join(__dir__, name)))
    end
  end
end

abort 'usage: ruby ci-routing.rb CANDIDATE NEW_DIRECTORY' unless ARGV.length == 2
RoutingInputs.new(*ARGV).prepare
