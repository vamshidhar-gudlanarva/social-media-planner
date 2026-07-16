import sys

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

from crewai import Agent, Crew, Process, Task
from crewai.project import CrewBase, agent, crew, task
from crewai_tools import SerperDevTool
import os
from crewai import LLM

from social_media_planner.tools.custom_tool import ContentPackageTool

# ---------- #1 Agentcore imports  --------------------
from bedrock_agentcore.runtime import BedrockAgentCoreApp
app = BedrockAgentCoreApp()
#Initialize SerperDev Tool
serper_dev_tool=SerperDevTool(api_key=os.getenv("SERPER_API_KEY"))
content_package_tool=ContentPackageTool()
llm=LLM(model="bedrock/us.amazon.nova-pro-v1:0")
# If you want to run a snippet of code before or after the crew starts,
# you can use the @before_kickoff and @after_kickoff decorators
# https://docs.crewai.com/concepts/crews#example-crew-class-with-decorators

@CrewBase
class SocialMediaPlanner():
    """SocialMediaPlanner crew"""

    # Learn more about YAML configuration files here:
    # Agents: https://docs.crewai.com/concepts/agents#yaml-configuration-recommended
    # Tasks: https://docs.crewai.com/concepts/tasks#yaml-configuration-recommended
    agents_config = 'config/agents.yaml'
    tasks_config = 'config/tasks.yaml'

    # If you would like to add tools to your agents, you can learn more about it here:
    # https://docs.crewai.com/concepts/agents#agent-tools
    @agent
    def content_researcher(self) -> Agent:
        return Agent(
            config=self.agents_config['content_researcher'],
            verbose=True,
            tools=[serper_dev_tool, content_package_tool],
            llm=llm
        )

    @agent
    def content_planner(self) -> Agent:
        return Agent(
            config=self.agents_config['content_planner'],
            verbose=True,
            llm=llm
        )

    # To learn more about structured task outputs,
    # task dependencies, and task callbacks, check out the documentation:
    # https://docs.crewai.com/concepts/tasks#overview-of-a-task
    @task
    def research_task(self) -> Task:
        return Task(
            config=self.tasks_config['research_task'],
        )

    @task
    def planning_task(self) -> Task:
        return Task(
            config=self.tasks_config['planning_task'],
            output_file='content_plan.md'
        )

    @crew
    def crew(self) -> Crew:
        """Creates the SocialMediaPlanner crew"""
        # To learn how to add knowledge sources to your crew, check out the documentation:
        # https://docs.crewai.com/concepts/knowledge#what-is-knowledge

        return Crew(
            agents=self.agents, # Automatically created by the @agent decorator
            tasks=self.tasks, # Automatically created by the @task decorator
            process=Process.sequential,
            verbose=True,
            # process=Process.hierarchical, # In case you wanna use that instead https://docs.crewai.com/how-to/Hierarchical/
        )

#3 --------@agentcore.entrypoint decorator- Python decorator within the Bedrock AgentCore SDK--------------------
#  Function to be executed by the runtime on an event (prompt) & Creates WebServer Endpoints
@app.entrypoint
def agent_invocation(payload, context):
    """Handler for agent invocation"""
    print(f'Payload: {payload}')
    try:
        # Extract user input from payload
        user_input = payload.get("topic", "Sustainable Fashion")
        print(f"Processing content topic: {user_input}")

        # Crew Execution - Creates an instance of the SocialMediaPlanner class and run crew method
        content_crew_instance = SocialMediaPlanner()
        crew = content_crew_instance.crew()
        # Starts the sequential agent workflow
        result = crew.kickoff(inputs={'topic': user_input})

        print("Context:\n-------\n", context)
        print("Result Raw:\n*******\n", result.raw)

        # Safely access json_dict if it exists
        if hasattr(result, 'json_dict'):
            print("Result JSON:\n*******\n", result.json_dict)

        return {"result": result.raw}

    except Exception as e:
        print(f'Exception occurred: {e}')
        return {"error": f"An error occurred: {str(e)}"}

# Local test function
def test_local():
    """Test the crew locally without AgentCore"""
    try:
        crew_instance = SocialMediaPlanner()
        crew = crew_instance.crew()
        result = crew.kickoff(inputs={'topic': 'Plan social media content for Sustainable Fashion'})
        print("Result:", result.raw)
        return result
    except Exception as e:
        print(f"Error: {e}")
        return None

if __name__ == "__main__":
    app.run(port=8080)
